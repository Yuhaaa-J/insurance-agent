from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.product.models import Product


class ProductRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    ######根据保险类别查询函数，默认只查询active的保险
    async def find_by_category(
        self,
        category: str | None = None,
    ) -> list[Product]:
        # 1.组装查询条件
        # 1.1.默认只查询active状态的产品
        conditions = [Product.status == "active"]
        # 1.2.如果有category，则添加category过滤
        if category:
            conditions.append(Product.category == category)

        # 2.查询产品列表，执行的就是一条sql语句
        products = await self.session.scalars(
            select(Product)
            .where(*conditions)
            .order_by(Product.id.asc())
        )
        return products.all()


    ####根据两个保险类别查询指定个数的保险
    #####类别位life和medical，指定查询5个
    async def find_limited_by_category(
        self,
        category: str ,
        premium_min: Decimal,  ###只返回最低保费小于这个值的
        limit: int ,
    ) -> list[Product]:
        """必填参数"""
        conditions = [Product.status == "active", Product.category == category]

        """动态条件拼接"""
        if premium_min is not None:
            conditions.append(Product.min_premium < premium_min)

        """执行数据库查询"""
        products = await self.session.scalars(
            select(Product)   ##查的哪个表
            .where(*conditions)   ##查询条件
            .order_by(Product.id.asc(),Product.min_premium.asc().nullslast())
            .limit(limit)
        )
        return products.all()


    #### 按 id 查询产品
    async def find_by_id(self, product_id: int) -> Product | None:
        return await self.session.get(Product, product_id)


    #### 按产品名称查询（工具只拿得到名称，拿不到 id）
    async def find_by_name(self, name: str) -> Product | None:
        # 1.先精确匹配
        product = await self.session.scalar(
            select(Product).where(Product.name == name)
        )
        if product is not None:
            return product

        # 2.再做忽略大小写的包含匹配，兼容"众安尊享e生"这种简称
        return await self.session.scalar(
            select(Product)
            .where(Product.name.ilike(f"%{name}%"))
            .order_by(Product.id.asc())
            .limit(1)
        )