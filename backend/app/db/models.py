"""
数据库模型定义 - 支持多租户和 RBAC
"""
from sqlalchemy import Column, BigInteger, String, DateTime, Text, Integer, Boolean, ForeignKey, Table
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base


# 多对多关系表
user_role_association = Table(
    'user_role_association',
    Base.metadata,
    Column('user_id', BigInteger, ForeignKey('users.id'), primary_key=True),
    Column('role_id', BigInteger, ForeignKey('roles.id'), primary_key=True),
)

role_permission_association = Table(
    'role_permission_association',
    Base.metadata,
    Column('role_id', BigInteger, ForeignKey('roles.id'), primary_key=True),
    Column('permission_id', BigInteger, ForeignKey('permissions.id'), primary_key=True),
)

role_menu_association = Table(
    'role_menu_association',
    Base.metadata,
    Column('role_id', BigInteger, ForeignKey('roles.id'), primary_key=True),
    Column('menu_id', BigInteger, ForeignKey('menus.id'), primary_key=True),
)


class Tenant(Base):
    """租户模型"""
    __tablename__ = "tenants"
    
    id = Column(BigInteger, primary_key=True, index=True, comment="租户ID（雪花算法）")
    name = Column(String(100), nullable=False, unique=True, index=True, comment="租户名称")
    code = Column(String(50), nullable=False, unique=True, index=True, comment="租户代码")
    schema_name = Column(String(50), nullable=False, unique=True, index=True, comment="Schema名称")
    status = Column(String(20), default="active", index=True, comment="状态：active/inactive")
    description = Column(Text, comment="描述")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="更新时间")


class User(Base):
    """用户模型 - 支持多租户"""
    __tablename__ = "users"
    
    id = Column(BigInteger, primary_key=True, index=True, comment="用户ID（雪花算法）")
    tenant_id = Column(BigInteger, ForeignKey('tenants.id'), nullable=False, index=True, comment="租户ID")
    username = Column(String(50), nullable=False, index=True, comment="用户名")
    email = Column(String(100), nullable=False, index=True, comment="邮箱（加密）")
    password_hash = Column(String(255), nullable=False, comment="密码哈希")
    phone = Column(String(20), index=True, comment="手机号（加密）")
    id_card = Column(String(50), comment="身份证号（加密）")
    is_active = Column(Boolean, default=True, comment="是否激活")
    is_superuser = Column(Boolean, default=False, comment="是否超级用户")
    oauth_provider = Column(String(20), comment="OAuth 提供商：github/google")
    oauth_id = Column(String(100), comment="OAuth ID")
    last_login = Column(DateTime(timezone=True), comment="最后登录时间")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="更新时间")
    
    # 关系
    tenant = relationship("Tenant", backref="users")
    roles = relationship("Role", secondary=user_role_association, back_populates="users")
    
    # 唯一约束：同一租户内用户名和邮箱唯一
    __table_args__ = (
        {'comment': '用户表'},
    )


class Role(Base):
    """角色模型"""
    __tablename__ = "roles"
    
    id = Column(BigInteger, primary_key=True, index=True, comment="角色ID（雪花算法）")
    tenant_id = Column(BigInteger, ForeignKey('tenants.id'), nullable=False, index=True, comment="租户ID")
    name = Column(String(50), nullable=False, index=True, comment="角色名称")
    code = Column(String(50), nullable=False, index=True, comment="角色代码")
    description = Column(Text, comment="描述")
    is_system = Column(Boolean, default=False, comment="是否系统角色")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="更新时间")
    
    # 关系
    tenant = relationship("Tenant", backref="roles")
    users = relationship("User", secondary=user_role_association, back_populates="roles")
    permissions = relationship("Permission", secondary=role_permission_association, back_populates="roles")
    menus = relationship("Menu", secondary=role_menu_association, back_populates="roles")
    
    # 唯一约束：同一租户内角色代码唯一
    __table_args__ = (
        {'comment': '角色表'},
    )


class Permission(Base):
    """权限模型"""
    __tablename__ = "permissions"
    
    id = Column(BigInteger, primary_key=True, index=True, comment="权限ID（雪花算法）")
    tenant_id = Column(BigInteger, ForeignKey('tenants.id'), nullable=False, index=True, comment="租户ID")
    name = Column(String(100), nullable=False, comment="权限名称")
    code = Column(String(100), nullable=False, index=True, comment="权限代码")
    resource = Column(String(100), nullable=False, index=True, comment="资源标识")
    action = Column(String(50), nullable=False, comment="操作：create/read/update/delete")
    description = Column(Text, comment="描述")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    
    # 关系
    tenant = relationship("Tenant", backref="permissions")
    roles = relationship("Role", secondary=role_permission_association, back_populates="permissions")
    
    # 唯一约束：同一租户内权限代码唯一
    __table_args__ = (
        {'comment': '权限表'},
    )


class Menu(Base):
    """菜单模型"""
    __tablename__ = "menus"
    
    id = Column(BigInteger, primary_key=True, index=True, comment="菜单ID（雪花算法）")
    tenant_id = Column(BigInteger, ForeignKey('tenants.id'), nullable=False, index=True, comment="租户ID")
    parent_id = Column(BigInteger, ForeignKey('menus.id'), nullable=True, index=True, comment="父菜单ID")
    name = Column(String(100), nullable=False, comment="菜单名称")
    path = Column(String(200), comment="路由路径")
    icon = Column(String(50), comment="图标")
    sort_order = Column(Integer, default=0, comment="排序")
    is_visible = Column(Boolean, default=True, comment="是否可见")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="更新时间")
    
    # 关系
    tenant = relationship("Tenant", backref="menus")
    parent = relationship("Menu", remote_side=[id], backref="children")
    roles = relationship("Role", secondary=role_menu_association, back_populates="menus")
    
    __table_args__ = (
        {'comment': '菜单表'},
    )


class Task(Base):
    """任务模型 - 支持多租户"""
    __tablename__ = "tasks"
    
    id = Column(BigInteger, primary_key=True, index=True, comment="任务ID（雪花算法）")
    tenant_id = Column(BigInteger, ForeignKey('tenants.id'), nullable=False, index=True, comment="租户ID")
    user_id = Column(BigInteger, ForeignKey('users.id'), nullable=False, index=True, comment="创建用户ID")
    name = Column(String(200), nullable=False, comment="任务名称")
    description = Column(Text, comment="任务描述")
    status = Column(String(20), default="pending", index=True, comment="任务状态")
    priority = Column(Integer, default=0, comment="优先级")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="更新时间")
    
    # 关系
    tenant = relationship("Tenant", backref="tasks")
    user = relationship("User", backref="tasks")
    
    __table_args__ = (
        {'comment': '任务表'},
    )


class AuditLog(Base):
    """审计日志模型"""
    __tablename__ = "audit_logs"
    
    id = Column(BigInteger, primary_key=True, index=True, comment="日志ID（雪花算法）")
    tenant_id = Column(BigInteger, ForeignKey('tenants.id'), nullable=False, index=True, comment="租户ID")
    user_id = Column(BigInteger, ForeignKey('users.id'), nullable=True, index=True, comment="用户ID")
    action = Column(String(50), nullable=False, index=True, comment="操作类型")
    resource = Column(String(100), nullable=False, index=True, comment="资源类型")
    resource_id = Column(BigInteger, nullable=True, index=True, comment="资源ID")
    ip_address = Column(String(50), comment="IP地址")
    user_agent = Column(String(500), comment="用户代理")
    request_data = Column(Text, comment="请求数据")
    response_status = Column(Integer, comment="响应状态码")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True, comment="创建时间")
    
    # 关系
    tenant = relationship("Tenant", backref="audit_logs")
    user = relationship("User", backref="audit_logs")
    
    __table_args__ = (
        {'comment': '审计日志表'},
    )
