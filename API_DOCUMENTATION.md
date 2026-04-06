# Backend API Documentation

## Tổng quan

- Tên service: `Family Tree API`
- Base path cho API nghiệp vụ: `/api`
- Swagger UI khi app đang chạy: `/docs`
- OpenAPI JSON khi app đang chạy: `/api/openapi.json`
- Health endpoints nằm ngoài `/api`: `/health`, `/ready`
- Cơ chế xác thực: `Authorization: Bearer <access_token>`
- Hệ thống có duy nhất một `system admin`, được bootstrap bằng script `scripts/bootstrap_system_admin.py`
- Hầu hết endpoint đều yêu cầu đăng nhập, ngoại trừ:
  - `GET /health`
  - `GET /ready`
  - `POST /api/auth/login`
  - `POST /api/auth/register` tồn tại để tương thích client cũ nhưng luôn trả `403`

## Quy ước chung

- Format lỗi chung:

```json
{"detail": "message"}
```

- Common status codes:
  - `400`: dữ liệu không hợp lệ hoặc vi phạm rule nghiệp vụ
  - `401`: sai thông tin đăng nhập hoặc token không hợp lệ
  - `403`: không đủ quyền
  - `404`: không tìm thấy dữ liệu
  - `409`: conflict hoặc duplicate dữ liệu
  - `500`: lỗi nội bộ
- Pagination mặc định:
  - `skip=0`
  - `limit=100` cho đa số danh sách
  - `limit=50` cho notifications
  - `limit` tối đa là `200`
- Tree depth:
  - `ancestors.max_depth` mặc định `4`, tối đa `6`
  - `network.max_depth` mặc định `2`, tối đa `6`
- `POST /api/auth/login` dùng `application/x-www-form-urlencoded`, không dùng JSON
- Các field tháng/ngày được validate:
  - `month`: `1..12`
  - `day`: `1..31`

## Quyền hệ thống

| Role | Quyền chính |
| --- | --- |
| `system admin` | Tạo user trên hệ thống, tạo clan và chỉ định owner cho clan |

Ghi chú:

- Chỉ có tối đa một user có `is_system_admin = true`.
- `system admin` là quyền toàn hệ thống, tách biệt với `owner/admin/editor/viewer` ở cấp clan.
- `system admin` không tự động trở thành thành viên của clan khi tạo clan cho người khác.

## Phân quyền theo clan

| Role | Quyền chính |
| --- | --- |
| `viewer` | Đọc clan, members, relationships, tree, stats, events, custom events, export data |
| `editor` | Toàn bộ quyền `viewer` + tạo/sửa/xóa members, relationships, custom events |
| `admin` | Toàn bộ quyền `editor` + sửa clan, thêm/sửa clan memberships, import data |
| `owner` | Toàn bộ quyền `admin` + xóa clan, xóa clan membership |

Ghi chú:

- Quyền clan chỉ áp dụng cho endpoint có `clan_id`.
- Một số rule đặc biệt:
  - Không thể gán role `owner` qua API membership thông thường.
  - Không thể remove hoặc deactivate owner của clan.
  - `PATCH /api/users/{user_id}/status` không dùng quyền clan trực tiếp, nhưng actor phải là `owner` hoặc `admin` trong ít nhất một clan dùng chung với user mục tiêu.

## Shared Request Models

- `UserCreate`
  - `phone_number: str`
  - `password: str` với độ dài `6..72`
  - `full_name?: str`
- `ChangePasswordRequest`
  - `current_password: str`
  - `new_password: str` với độ dài `6..72`
- `UserSelfUpdate`
  - `phone_number?: str`
  - `full_name?: str`
  - `avatar_url?: str`
- `ManagedUserCreate`
  - `phone_number: str`
  - `full_name?: str`
  - `avatar_url?: str`
  - `password?: str`
  - `is_active: bool = true`
  - `must_change_password: bool = true`
  - Nếu không truyền `password`, hệ thống dùng chính `phone_number` làm mật khẩu khởi tạo
- `ClanCreate`
  - `name: str`
  - `description?: str`
  - `avatar_url?: str`
- `ClanProvisionCreate`
  - `name: str`
  - `description?: str`
  - `avatar_url?: str`
  - `owner_user_id: UUID`
- `ClanUpdate`
  - `name?: str`
  - `description?: str`
  - `avatar_url?: str`
- `ClanMemberCreate`
  - `user_id: UUID`
  - `role: "admin" | "editor" | "viewer"` mặc định `viewer`
  - `linked_member_id?: UUID`
- `ClanMemberUpdate`
  - `role?: "admin" | "editor" | "viewer"`
  - `linked_member_id?: UUID`
  - `is_active?: bool`
- `MemberCreate`
  - `full_name: str`
  - `gender: "male" | "female" | "other"`
  - `birth_year?: int`
  - `birth_month?: int`
  - `birth_day?: int`
  - `death_year?: int`
  - `death_month?: int`
  - `death_day?: int`
  - `is_deceased: bool = false`
  - `is_in_law: bool = false`
  - `birth_order?: int`
  - `generation?: int`
  - `other_names?: str`
  - `avatar_url?: str`
  - `note?: str`
  - `phone_number?: str` theo regex `^(0|+84)\d{9,10}$`
  - `occupation?: str`
  - `current_residence?: str`
- `MemberUpdate`
  - Cùng field với `MemberCreate`, nhưng tất cả đều optional
- `RelationshipCreate`
  - `type: "marriage" | "biological_child" | "adopted_child"`
  - `person_a_id: UUID`
  - `person_b_id: UUID`
  - `note?: str`
  - `event_year?: int`
  - `event_month?: int`
  - `event_day?: int`
  - `end_year?: int`
  - `end_month?: int`
  - `end_day?: int`
  - `is_active: bool = true`
  - Rule: `person_a_id` và `person_b_id` không được trùng nhau
- `RelationshipUpdate`
  - `type?: "marriage" | "biological_child" | "adopted_child"`
  - `note?: str`
  - `event_year?: int`
  - `event_month?: int`
  - `event_day?: int`
  - `end_year?: int`
  - `end_month?: int`
  - `end_day?: int`
  - `is_active?: bool`
  - Lưu ý: không có field đổi `person_a_id` hoặc `person_b_id`
- `CustomEventCreate`
  - `title: str`
  - `description?: str`
  - `event_type: str = "custom"`
  - `event_year?: int`
  - `event_month?: int`
  - `event_day?: int`
  - `is_recurring: bool = false`
  - `member_ids: UUID[] = []`
  - Rule: `member_ids` không được trùng nhau
- `CustomEventUpdate`
  - Cùng field với `CustomEventCreate`, nhưng tất cả đều optional
  - `member_ids?: UUID[]`
- `ImportPayload`
  - `version: 2`
  - `persons: ImportMember[]`
  - `relationships: ImportRelationship[]`
  - Rule:
    - `persons[].id` không được trùng nhau
    - mọi `relationship.person_a_id` và `relationship.person_b_id` phải tồn tại trong `persons`
    - không được có relationship trùng lặp trong payload

## Shared Response Models

- `Token`
  - `access_token: str`
  - `token_type: str`
  - `must_change_password: bool`
- `UserResponse`
  - `id: UUID`
  - `phone_number: str`
  - `full_name?: str`
  - `avatar_url?: str`
  - `is_active: bool`
  - `must_change_password: bool`
  - `is_system_admin: bool`
  - `created_at: datetime`
  - `updated_at: datetime`
- `UserMeResponse`
  - toàn bộ field của `UserResponse`
  - `clans: {id, name, role}[]`
- `ClanResponse`
  - `id: UUID`
  - `name: str`
  - `description?: str`
  - `avatar_url?: str`
  - `created_by?: UUID`
  - `created_at: datetime`
  - `updated_at: datetime`
- `ClanMemberResponse`
  - `id: UUID`
  - `clan_id: UUID`
  - `user_id: UUID`
  - `role: str`
  - `linked_member_id?: UUID`
  - `is_active: bool`
  - `joined_at: datetime`
- `MemberResponse`
  - toàn bộ field của `MemberCreate`
  - `id: UUID`
  - `clan_id: UUID`
  - `death_month_lunar?: int`
  - `death_day_lunar?: int`
  - `created_at: datetime`
  - `updated_at: datetime`
- `RelationshipResponse`
  - toàn bộ field của `RelationshipCreate`
  - `id: UUID`
  - `clan_id: UUID`
  - `created_at: datetime`
  - `updated_at: datetime`
- `TreeResponse`
  - `root_id: UUID`
  - `members: MemberResponse[]`
  - `relationships: RelationshipResponse[]`
- `StatsResponse`
  - `total: int`
  - `male: int`
  - `female: int`
  - `other: int`
  - `deceased: int`
  - `living: int`
  - `daughters_in_law: int`
  - `sons_in_law: int`
  - `first_born: int`
  - `generation_breakdown: {gen, count}[]`
- `EventsResponse`
  - `upcoming_birthdays: EventMember[]`
  - `upcoming_death_anniversaries: EventMember[]`
- `EventMember`
  - `id: UUID`
  - `full_name: str`
  - `birth_year?: int`
  - `birth_month?: int`
  - `birth_day?: int`
  - `death_year?: int`
  - `death_month?: int`
  - `death_day?: int`
  - `death_month_lunar?: int`
  - `death_day_lunar?: int`
  - `is_deceased: bool`
- `CustomEventResponse`
  - `id: UUID`
  - `clan_id: UUID`
  - `title: str`
  - `description?: str`
  - `event_type: str`
  - `event_year?: int`
  - `event_month?: int`
  - `event_day?: int`
  - `is_recurring: bool`
  - `created_by?: UUID`
  - `member_ids: UUID[]`
  - `created_at: datetime`
  - `updated_at: datetime`
- `NotificationResponse`
  - `id: UUID`
  - `clan_id?: UUID`
  - `sender_id?: UUID`
  - `recipient_id: UUID`
  - `title: str`
  - `message?: str`
  - `notification_type: str`
  - `reference_type?: str`
  - `reference_id?: UUID`
  - `is_read: bool`
  - `read_at?: datetime`
  - `created_at: datetime`

## Endpoint Catalog

### Health

| Method | Path | Auth | Request | Response | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/health` | No | - | `200 {status, version}` | Liveness check |
| `GET` | `/ready` | No | - | `200 {status, database, version}` | Kiểm tra kết nối DB, có thể trả `503` nếu DB chưa sẵn sàng |

### Auth

| Method | Path | Auth | Request | Response | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| `POST` | `/api/auth/register` | No | JSON `UserCreate` | `403 {detail}` | Public registration đã bị tắt |
| `POST` | `/api/auth/login` | No | Form `username`, `password` | `200 Token` | `username` chính là số điện thoại |
| `POST` | `/api/auth/change-password` | Bearer | JSON `ChangePasswordRequest` | `200 UserResponse` | Sau khi đổi mật khẩu thành công, `must_change_password=false` |

### Users

| Method | Path | Auth | Request | Response | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| `POST` | `/api/users` | Bearer + `system admin` | JSON `ManagedUserCreate` | `201 UserResponse` | Dùng để provision user trên hệ thống; nếu không truyền password thì dùng `phone_number` |
| `GET` | `/api/users/me` | Bearer | - | `200 UserMeResponse` | Lấy profile hiện tại cùng danh sách clan đang tham gia |
| `PATCH` | `/api/users/{user_id}` | Bearer | JSON `UserSelfUpdate` | `200 UserResponse` | Chỉ được sửa profile của chính mình |
| `PATCH` | `/api/users/{user_id}/status` | Bearer | Query `is_active: bool` | `200 UserResponse` | Không thể đổi trạng thái chính mình; actor phải là `owner/admin` trong clan dùng chung |

### Clans

| Method | Path | Auth | Request | Response | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/api/clans` | Bearer | - | `200 ClanResponse[]` | Chỉ trả về clan mà current user là thành viên |
| `POST` | `/api/clans` | Bearer + `system admin` | JSON `ClanProvisionCreate` | `201 ClanResponse` | `system admin` tạo clan và gán `owner_user_id` làm `owner`; người tạo không tự động thành owner |
| `GET` | `/api/clans/{clan_id}` | Bearer + clan `viewer` | Path `clan_id` | `200 ClanResponse` | Đọc thông tin clan |
| `PATCH` | `/api/clans/{clan_id}` | Bearer + clan `admin` | JSON `ClanUpdate` | `200 ClanResponse` | Cập nhật thông tin clan |
| `DELETE` | `/api/clans/{clan_id}` | Bearer + clan `owner` | Path `clan_id` | `204 No Content` | Xóa clan |
| `GET` | `/api/clans/{clan_id}/members-link` | Bearer + clan `viewer` | Path `clan_id` | `200 ClanMemberResponse[]` | Danh sách membership giữa user và clan, không phải danh sách family members |
| `POST` | `/api/clans/{clan_id}/members-link` | Bearer + clan `admin` | JSON `ClanMemberCreate` | `201 ClanMemberResponse` | `linked_member_id` phải thuộc clan, và mỗi member chỉ được link tới tối đa một user |
| `PATCH` | `/api/clans/{clan_id}/members-link/{user_id}` | Bearer + clan `admin` | JSON `ClanMemberUpdate` | `200 ClanMemberResponse` | Không thể promote thành `owner`; không thể demote/deactivate owner |
| `DELETE` | `/api/clans/{clan_id}/members-link/{user_id}` | Bearer + clan `owner` | Path `clan_id`, `user_id` | `204 No Content` | Không thể remove owner của clan |

### Members

| Method | Path | Auth | Request | Response | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/api/clans/{clan_id}/members` | Bearer + clan `viewer` | Query `skip`, `limit` | `200 MemberResponse[]` | `limit` tối đa `200` |
| `GET` | `/api/clans/{clan_id}/members/{member_id}` | Bearer + clan `viewer` | Path `member_id` | `200 MemberResponse` | Đọc chi tiết một thành viên |
| `POST` | `/api/clans/{clan_id}/members` | Bearer + clan `editor` | JSON `MemberCreate` | `201 MemberResponse` | Nếu có `phone_number`, hệ thống có thể tự tạo hoặc link `User` tương ứng; mật khẩu mặc định của user mới sẽ là chính số điện thoại và `must_change_password=true` |
| `PATCH` | `/api/clans/{clan_id}/members/{member_id}` | Bearer + clan `editor` | JSON `MemberUpdate` | `200 MemberResponse` | Khi thay đổi ngày mất, hệ thống tự tính lại `death_month_lunar` và `death_day_lunar` |
| `DELETE` | `/api/clans/{clan_id}/members/{member_id}` | Bearer + clan `editor` | Path `member_id` | `204 No Content` | Xóa thành viên khỏi clan |

### Relationships

| Method | Path | Auth | Request | Response | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/api/clans/{clan_id}/relationships` | Bearer + clan `viewer` | Query `skip`, `limit` | `200 RelationshipResponse[]` | `limit` tối đa `200` |
| `POST` | `/api/clans/{clan_id}/relationships` | Bearer + clan `editor` | JSON `RelationshipCreate` | `201 RelationshipResponse` | Hai member phải tồn tại trong clan; duplicate relationship trả `409` |
| `PATCH` | `/api/clans/{clan_id}/relationships/{relationship_id}` | Bearer + clan `editor` | JSON `RelationshipUpdate` | `200 RelationshipResponse` | Không đổi được `person_a_id` và `person_b_id` qua endpoint này |
| `DELETE` | `/api/clans/{clan_id}/relationships/{relationship_id}` | Bearer + clan `editor` | Path `relationship_id` | `204 No Content` | Xóa relationship |

### Tree

| Method | Path | Auth | Request | Response | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/api/clans/{clan_id}/tree/{person_id}` | Bearer + clan `viewer` | Path `person_id` | `200 TreeResponse` | Cây gia phả xoay quanh root member |
| `GET` | `/api/clans/{clan_id}/tree/{person_id}/ancestors` | Bearer + clan `viewer` | Query `max_depth` mặc định `4`, tối đa `6` | `200 TreeResponse` | Chỉ lấy nhánh tổ tiên |
| `GET` | `/api/clans/{clan_id}/tree/{person_id}/network` | Bearer + clan `viewer` | Query `max_depth` mặc định `2`, tối đa `6` | `200 TreeResponse` | Mạng quan hệ gia đình gần |

### Stats

| Method | Path | Auth | Request | Response | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/api/clans/{clan_id}/stats` | Bearer + clan `viewer` | - | `200 StatsResponse` | Thống kê tổng quan theo clan |

### Events

| Method | Path | Auth | Request | Response | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/api/clans/{clan_id}/events` | Bearer + clan `viewer` | - | `200 EventsResponse` | Trả về sinh nhật sắp tới và ngày giỗ sắp tới dựa trên ngày hệ thống hiện tại |

### Custom Events

| Method | Path | Auth | Request | Response | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/api/clans/{clan_id}/custom-events` | Bearer + clan `viewer` | Query `skip`, `limit` | `200 CustomEventResponse[]` | `limit` tối đa `200` |
| `GET` | `/api/clans/{clan_id}/custom-events/{event_id}` | Bearer + clan `viewer` | Path `event_id` | `200 CustomEventResponse` | Đọc chi tiết event |
| `POST` | `/api/clans/{clan_id}/custom-events` | Bearer + clan `editor` | JSON `CustomEventCreate` | `201 CustomEventResponse` | `member_ids` phải unique và mọi member phải thuộc clan |
| `PATCH` | `/api/clans/{clan_id}/custom-events/{event_id}` | Bearer + clan `editor` | JSON `CustomEventUpdate` | `200 CustomEventResponse` | Nếu có `member_ids`, danh sách mới cũng phải hợp lệ trong clan |
| `DELETE` | `/api/clans/{clan_id}/custom-events/{event_id}` | Bearer + clan `editor` | Path `event_id` | `204 No Content` | Xóa event |

### Data Transfer

| Method | Path | Auth | Request | Response | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/api/clans/{clan_id}/data/export` | Bearer + clan `viewer` | - | `200 {version, timestamp, persons, relationships}` | Export toàn bộ dữ liệu clan sang JSON |
| `POST` | `/api/clans/{clan_id}/data/import` | Bearer + clan `admin` | JSON `ImportPayload` | `200 {message}` | Import vào clan hiện tại; `version` phải là `2` |

Shape export trả về:

- `version`
- `timestamp`
- `persons[]`: gần giống `ImportMember`
- `relationships[]`: gần giống `ImportRelationship`

### Notifications

| Method | Path | Auth | Request | Response | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/api/notifications` | Bearer | Query `skip`, `limit`, `unread_only` | `200 NotificationResponse[]` | Chỉ lấy notification của current user |
| `POST` | `/api/notifications/{notification_id}/read` | Bearer | Path `notification_id` | `200 {message}` | Đánh dấu 1 notification là đã đọc |
| `POST` | `/api/notifications/read-all` | Bearer | - | `200 {message}` | Đánh dấu toàn bộ notification của current user là đã đọc |

## Ghi chú nghiệp vụ quan trọng

- `system admin` được tạo một lần bằng script `python scripts/bootstrap_system_admin.py --phone-number ... --password ... --full-name ...`.
- Public registration đã bị tắt; user thường chỉ được tạo bởi `system admin` hoặc được auto-create nội bộ khi thêm `Member` có `phone_number`.
- `POST /api/users` là luồng provision user dành riêng cho `system admin`.
- `POST /api/clans` là luồng provision clan dành riêng cho `system admin`; owner của clan được chỉ định qua `owner_user_id`.
- Tạo member có `phone_number` có thể tạo luôn user đăng nhập tương ứng nếu số điện thoại đó chưa có trong hệ thống.
- User auto-create từ member phone luôn là user thường, không bao giờ là `system admin`.
- Quan hệ `members-link` dùng để nối `User` với `Member` trong clan, không phải dữ liệu cây phả hệ.
- `PATCH /api/users/{user_id}` chỉ cho phép sửa profile của chính mình dù endpoint có `user_id`.
- `PATCH /api/users/{user_id}/status` dùng query param `is_active`, không có JSON body.
- `RelationshipUpdate` không hỗ trợ đổi hai đầu quan hệ.
- `ImportPayload` được validate chặt trước khi import: version, person IDs, relationship references và duplicate relationships.
