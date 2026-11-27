from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.database import get_session
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.claim.exceptions import ApplicationFormNotFoundError
from app.modules.claim.pdf import build_application_form


from app.modules.claim.schemas import (
    ClaimGuideMaterial,
    ClaimGuideResponse,
    ClaimGuideStep,
)


from app.modules.policy.exceptions import PolicyNotFoundError
from app.modules.policy.repository import PolicyRepository
from app.modules.product.models import Product

router = APIRouter(prefix="/api/v1/claim-guides", tags=["理赔指引"])

CurrentUser = Annotated[User, Depends(get_current_user)]

DOWNLOAD_URI = "/api/v1/claim-guides/application-form"

COMMON_NOTES = [
    "本商城不直接受理、审核或支付理赔。",
    "具体材料、时效和结论以承保公司要求为准。",
]

# 按险种给不同的理赔材料/步骤模板（教学用静态模板）
GUIDE_TEMPLATES: dict[str, dict] = {
    "medical": {
        "steps": [
            {"title": "准备材料", "description": "按保单责任和就诊情况准备病历、发票、费用清单等材料。"},
            {"title": "联系承保公司", "description": "拨打保单上的理赔电话报案，确认是否需要补充材料。"},
            {"title": "提交材料", "description": "按承保公司要求线上上传或邮寄纸质材料。"},
            {"title": "等待审核与赔付", "description": "审核通过后理赔款会转入预留的银行卡。"},
        ],
        "materials": [
            {"name": "理赔申请书", "required": True, "remark": "可下载教学版申请表参考填写。"},
            {"name": "被保人身份证件", "required": True, "remark": "正反面复印件或照片。"},
            {"name": "医疗费用发票与费用清单", "required": True, "remark": "医院盖章的原始票据。"},
            {"name": "病历或出院小结", "required": True, "remark": "门诊病历、住院病案首页或出院记录。"},
            {"name": "银行卡信息", "required": True, "remark": "用于接收理赔款。"},
        ],
    },
    "accident": {
        "steps": [
            {"title": "及时报案", "description": "事故发生后尽快联系承保公司报案，保留现场证据。"},
            {"title": "准备材料", "description": "准备事故证明、医疗票据和身份材料。"},
            {"title": "提交材料", "description": "按承保公司要求提交理赔申请。"},
            {"title": "等待审核与赔付", "description": "审核通过后理赔款转入指定账户。"},
        ],
        "materials": [
            {"name": "理赔申请书", "required": True, "remark": "可下载教学版申请表参考填写。"},
            {"name": "事故证明", "required": True, "remark": "交警事故认定书、单位证明或社区证明等。"},
            {"name": "医疗票据", "required": False, "remark": "涉及意外医疗时提供。"},
            {"name": "被保人身份证件", "required": True, "remark": "正反面复印件或照片。"},
            {"name": "银行卡信息", "required": True, "remark": "用于接收理赔款。"},
        ],
    },
    "critical_illness": {
        "steps": [
            {"title": "确诊与报案", "description": "确诊后联系承保公司报案，确认等待期和疾病定义。"},
            {"title": "准备材料", "description": "准备诊断证明、病理报告等医学材料。"},
            {"title": "提交材料", "description": "按承保公司要求提交理赔申请。"},
            {"title": "等待审核与赔付", "description": "审核通过后一次性给付保险金。"},
        ],
        "materials": [
            {"name": "理赔申请书", "required": True, "remark": "可下载教学版申请表参考填写。"},
            {"name": "二级以上医院诊断证明", "required": True, "remark": "需加盖医院诊断证明专用章。"},
            {"name": "病理/影像/检验报告", "required": True, "remark": "与所申请疾病相关的检查报告。"},
            {"name": "被保人身份证件", "required": True, "remark": "正反面复印件或照片。"},
            {"name": "银行卡信息", "required": True, "remark": "用于接收理赔款。"},
        ],
    },
    "life": {
        "steps": [
            {"title": "报案", "description": "被保险人身故或全残后，受益人应及时报案。"},
            {"title": "准备材料", "description": "准备身故证明、受益人身份证明等材料。"},
            {"title": "提交材料", "description": "由受益人按承保公司要求提交理赔申请。"},
            {"title": "等待审核与赔付", "description": "审核通过后保险金给付给受益人。"},
        ],
        "materials": [
            {"name": "理赔申请书", "required": True, "remark": "可下载教学版申请表参考填写。"},
            {"name": "身故/全残证明", "required": True, "remark": "死亡证明、户籍注销证明或伤残鉴定书。"},
            {"name": "受益人身份证明", "required": True, "remark": "受益人与被保人关系证明。"},
            {"name": "保险合同", "required": True, "remark": "保单原件或电子保单。"},
            {"name": "银行卡信息", "required": True, "remark": "用于接收保险金。"},
        ],
    },
}


### 下载理赔申请表（PDF，无需登录，文档 10.3）
@router.get("/application-form")
async def download_application_form() -> Response:
    try:
        content = build_application_form()
    except FileNotFoundError:
        raise ApplicationFormNotFoundError from None

    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="claim-application-form.pdf"'},
    )


### 查询理赔指引（文档 10.4）
@router.get("/{policy_id}", response_model=ClaimGuideResponse)
async def get_claim_guide(
    policy_id: UUID,
    current_user: CurrentUser,
    session: AsyncSession = Depends(get_session),
) -> ClaimGuideResponse:
    policy = await PolicyRepository(session).get_by_id(policy_id, current_user.id)
    if policy is None:
        raise PolicyNotFoundError

    product = await session.get(Product, policy.product_id)
    category = (policy.coverage_snapshot or {}).get("category")
    category = category or (product.category if product else "medical")
    template = GUIDE_TEMPLATES.get(category, GUIDE_TEMPLATES["medical"])

    return ClaimGuideResponse(
        policy_id=policy.id,
        product_id=policy.product_id,
        product_name=product.name if product else f"产品 #{policy.product_id}",
        download_uri=DOWNLOAD_URI,
        steps=[ClaimGuideStep(**step) for step in template["steps"]],
        materials=[ClaimGuideMaterial(**material) for material in template["materials"]],
        notes=[*COMMON_NOTES],
    )
