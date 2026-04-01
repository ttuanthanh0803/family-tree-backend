from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from crud import user_crud
from db.models.user import User
from db.models.member import Member
from schemas.user_schema import UserCreate, UserUpdate
from core.exceptions import UserNotFoundException, UserAlreadyExistsException, AppException
from core.security import get_password_hash

class UserService:
    @staticmethod
    async def get_users(db: AsyncSession, skip: int = 0, limit: int = 100) -> list[User]:
        return await user_crud.get_users(db, skip=skip, limit=limit)

    @staticmethod
    async def create_user(db: AsyncSession, user_in: UserCreate, is_first_user: bool = False) -> User:
        existing_user = await user_crud.get_user_by_phone(db, phone_number=user_in.phone_number)
        if existing_user:
            raise UserAlreadyExistsException(
                f"Tài khoản với số điện thoại {user_in.phone_number} đã tồn tại trong hệ thống. Vui lòng tìm kiếm và chỉnh sửa quyền (Role) cho tài khoản này thay vì tạo mới."
            )

        # Auto-link logic: Check if there's a member with this phone number
        linked_member_id = user_in.linked_member_id
        if not linked_member_id:
            member_result = await db.execute(
                select(Member).filter(Member.phone_number == user_in.phone_number)
            )
            member = member_result.scalars().first()
            if member:
                linked_member_id = member.id

        # Prepare user data
        user_data = user_in.model_dump()
        user_data["hashed_password"] = get_password_hash(user_data.pop("password"))
        user_data["role"] = "admin" if is_first_user else user_data.get("role", "member")
        user_data["linked_member_id"] = linked_member_id

        return await user_crud.create_user(db, user_data=user_data)

    @staticmethod
    async def update_user(db: AsyncSession, user_id: UUID, user_in: UserUpdate, current_user: User) -> User:
        user = await user_crud.get_user(db, user_id)
        if not user:
            raise UserNotFoundException()

        # Prevent self-demotion from admin
        if user.id == current_user.id and user_in.role is not None and user_in.role != "admin":
            raise AppException("Cannot change your own admin role", status_code=400)

        update_data = user_in.model_dump(exclude_unset=True)
        
        if "password" in update_data and update_data["password"]:
            update_data["hashed_password"] = get_password_hash(update_data.pop("password"))

        old_phone = user.phone_number
        new_phone = update_data.get("phone_number")

        updated_user = await user_crud.update_user(db, user=user, update_data=update_data)

        # If admin updates the user's phone number, we should attempt to re-link
        if new_phone and new_phone != old_phone and updated_user.linked_member_id is None:
            member_result = await db.execute(
                select(Member).filter(Member.phone_number == new_phone)
            )
            member = member_result.scalars().first()
            if member:
                updated_user.linked_member_id = member.id
                db.add(updated_user)
                await db.commit()

        return updated_user

    @staticmethod
    async def toggle_user_status(db: AsyncSession, user_id: UUID, is_active: bool, current_user: User) -> User:
        user = await user_crud.get_user(db, user_id)
        if not user:
            raise UserNotFoundException()

        if user.id == current_user.id:
            raise AppException("Cannot block your own account", status_code=400)

        update_data = {"is_active": is_active}
        return await user_crud.update_user(db, user=user, update_data=update_data)
