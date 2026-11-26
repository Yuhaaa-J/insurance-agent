######启动类，初始化FastAPI，项目启动入口
import sys
from contextlib import asynccontextmanager


from fastapi import FastAPI,Request
from fastapi.middleware.cors import CORSMiddleware

from app.agent.orchestrator import init_insurance_orchestrator
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
import uvicorn

from app.infra.checkpointer import init_checkpointer, close_checkpointer
from app.infra.database import close_database, check_database


from contextlib import asynccontextmanager

####挂载router
from app.modules.product.router import router as product_router
from app.modules.chat_threads.router import router as chat_thread_router
###注入路由
from app.modules.chat.router import router as chat_router
from app.modules.insurance_plan.router import router as insurance_plan_router
from app.modules.auth.router import router as auth_router
from app.modules.pricing.router import router as pricing_router
from app.modules.policy.router import router as policy_router
from app.modules.claim.router import router as claim_router
from app.modules.claim.guides import router as claim_guide_router





####导入全局异常基类以及JSONResponse
from app.core.exceptions import ApplicationError
from fastapi.responses import JSONResponse

###导入agent初始化函数
from  app.agent.insurance_advisor import init_insurance_agents




# 初始化日志系统
configure_logging(settings.logging.level)
logger = get_logger(__name__)


#生命周期管理
@asynccontextmanager
async def lifespan(app:FastAPI):
    ###rag相关管理
    from app.rag import close_rag  # 导入模块就会初始化
    from app.infra.database import check_database, close_database
    try:
        #初始化数据库
        logger.info(f"【{settings.app.name}】应用启动中...")
        await check_database()
        checkpointer = await init_checkpointer()
        #初始化保险顾问agent
        #app.state 是FastAPI的共享状态，用来保存与当前 FastAPI 应用实例共同存在的对象。
        #init_insurance_agents 是一个普通的同步函数（用 def 定义，而不是 async def）,无需等待

        ####修改生命周期函数，改为主graph,orchestrator
        app.state.agent = init_insurance_orchestrator(checkpointer)

        yield
    finally:
        #关闭数据库
        logger.info("应用关闭中... ")
        # 4.关闭RAG资源
        close_rag()
        await close_database()
        await close_checkpointer()









app = FastAPI(
    title=settings.app.name,
    debug=settings.app.debug,
    lifespan=lifespan,
)

@app.get("/health", summary="健康检测接口")
async def health_check() -> dict[str, str]:
    #日志记录
    logger.info("执行健康检查")
    return {"status": "ok"}



#####main中注入全局异常
####FastApi捕获任何异常或者他的任意子类都会进入这个处理器，
@app.exception_handler(ApplicationError)
async def handle_application_error(
    request: Request,
    exc: ApplicationError, # 捕获到的异常（这里用自定义异常基类捕获，所有业务异常都会匹配到）
) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code, # 异常中自带status
        content={
            "code": exc.code,        # 异常中自带code
            "message": exc.message,  # 异常中自带message
        },
    )


# 创建 app 后注册路由
app.include_router(product_router)
app.include_router(chat_thread_router)
app.include_router(chat_router)
app.include_router(insurance_plan_router)
app.include_router(auth_router)
app.include_router(pricing_router)
app.include_router(policy_router)
app.include_router(claim_router)
app.include_router(claim_guide_router)


#启动主机类
####checkpointer会出现连接异常，是因为windows中的问题
if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.app.host,
        port=settings.app.port,
        reload=False,
        loop= "asyncio:SelectorEventLoop" if sys.platform == "win32" else "auto",
    )