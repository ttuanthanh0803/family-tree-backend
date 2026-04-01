from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from crud import member_crud
from schemas.member_schema import MemberCreate, MemberUpdate
from db.models.member import Member
from db.models.user import User
from core.security import get_password_hash
from core.exceptions import MemberNotFoundException, PhoneAlreadyRegisteredException


class MemberService:
    @staticmethod
    async def get_member(db: AsyncSession, member_id: UUID) -> Member:
        member = await member_crud.get_member(db, member_id)
        if not member:
            raise MemberNotFoundException()
        return member

    @staticmethod
    async def get_members(
        db: AsyncSession, skip: int = 0, limit: int = 100
    ) -> list[Member]:
        return await member_crud.get_members(db, skip=skip, limit=limit)

    @staticmethod
    async def _check_phone_conflict(
        db: AsyncSession, phone_number: str, member_name: str, exclude_id: UUID | None = None
    ) -> None:
        """Raise if another member already uses this phone number."""
        existing = await member_crud.get_member_by_phone(db, phone_number)
        if not existing or (exclude_id and existing.id == exclude_id):
            return

        if existing.full_name.lower() == member_name.lower():
            raise PhoneAlreadyRegisteredException(
                f"Số điện thoại {phone_number} đã được đăng ký cho người khác. "
                f"Hãy xác nhận đây là thành viên mà bạn muốn thêm vào."
            )
        raise PhoneAlreadyRegisteredException(
            f"Số điện thoại {phone_number} đã được đăng ký cho thành viên [{existing.full_name}]. "
            f"Nếu đây chính xác là số điện thoại của thành viên bạn đang muốn thêm vào "
            f"hãy yêu cầu người đó dùng SĐT đăng nhập vào hệ thống và huỷ liên kết với "
            f"gia phả đang áp dụng trên số điện thoại."
        )

    @staticmethod
    async def _auto_link_user(db: AsyncSession, member: Member) -> None:
        """Auto-create or link a User account for a member's phone number."""
        if not member.phone_number:
            return

        user_result = await db.execute(
            select(User).filter(User.phone_number == member.phone_number)
        )
        existing_user = user_result.scalars().first()

        if not existing_user:
            new_user = User(
                phone_number=member.phone_number,
                hashed_password=get_password_hash(member.phone_number),
                full_name=member.full_name,
                role="member",
                linked_member_id=member.id,
                must_change_password=True,
            )
            db.add(new_user)
        elif existing_user.linked_member_id is None:
            existing_user.linked_member_id = member.id

    @staticmethod
    async def create_member(db: AsyncSession, member_in: MemberCreate) -> Member:
        if member_in.phone_number:
            await MemberService._check_phone_conflict(
                db, member_in.phone_number, member_in.full_name
            )

        new_member = await member_crud.create_member(db, member_in)

        await MemberService._auto_link_user(db, new_member)
        await db.commit()

        return new_member

    @staticmethod
    async def update_member(
        db: AsyncSession, member_id: UUID, member_in: MemberUpdate
    ) -> Member:
        member = await member_crud.get_member(db, member_id)
        if not member:
            raise MemberNotFoundException()

        if member_in.phone_number and member_in.phone_number != member.phone_number:
            await MemberService._check_phone_conflict(
                db, member_in.phone_number, member_in.full_name or member.full_name, exclude_id=member_id
            )

        old_phone = member.phone_number
        new_phone = member_in.phone_number if member_in.phone_number is not None else old_phone
        phone_changed = member_in.phone_number is not None and member_in.phone_number != old_phone

        updated_member = await member_crud.update_member(db, db_obj=member, obj_in=member_in)

        if phone_changed:
            # Unlink old user if it was linked to this member
            if old_phone:
                old_user_result = await db.execute(
                    select(User).filter(User.phone_number == old_phone)
                )
                old_user = old_user_result.scalars().first()
                if old_user and old_user.linked_member_id == updated_member.id:
                    await db.delete(old_user)

            # Auto-link new phone
            await MemberService._auto_link_user(db, updated_member)

        await db.commit()
        return updated_member

    @staticmethod
    async def delete_member(db: AsyncSession, member_id: UUID) -> None:
        # Cleanup auto-created users linked to this member
        user_result = await db.execute(
            select(User).filter(User.linked_member_id == member_id)
        )
        linked_user = user_result.scalars().first()
        if linked_user and linked_user.must_change_password:
            # Only delete auto-created users (password never changed)
            await db.delete(linked_user)

        success = await member_crud.delete_member(db, member_id)
        if not success:
            raise MemberNotFoundException()
