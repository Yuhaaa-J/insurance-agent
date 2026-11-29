from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.database import get_session
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.claim.exceptions import ApplicationFormNotFoundError
from app.modules.claim.guide_service import get_claim_guide_for_user
from app.modules.claim.pdf import build_application_form
from app.modules.claim.schemas import ClaimGuideResponse

router = APIRouter(prefix="/api/v1/claim-guides", tags=["理赔指引"])

CurrentUser = Annotated[User, Depends(get_current_user)]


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
    return await get_claim_guide_for_user(session, current_user.id, policy_id)
