# TỔNG QUAN TÍNH NĂNG BACKEND GIA PHẢ (FAMILY TREE API)

Tài liệu này ghi lại toàn bộ logic nghiệp vụ, các tính năng, và cấu trúc kiến trúc của Family Tree API.

---

## 1. Cấu trúc Database (Hybrid Architecture)

Ứng dụng sử dụng kiến trúc hybrid: **PostgreSQL** cho identity/admin và **ArangoDB** cho dữ liệu gia phả (graph).

### 1.1. PostgreSQL — Identity & Admin Context

| Bảng | Vai trò |
| --- | --- |
| `users` | Tài khoản đăng nhập. Login bằng `phone_number`. Có `is_system_admin` cho quản trị toàn hệ thống. |
| `clans` | Thông tin gia tộc: tên, mô tả, avatar. |
| `clan_members` | Ánh xạ user↔clan với `role` (owner/admin/editor/viewer). Trường `linked_person_id` (UUID) trỏ đến person trong ArangoDB — không có foreign key, chỉ là application-managed ID. |
| `notifications` | Thông báo nội bộ theo clan. |

### 1.2. ArangoDB — Genealogy Context

| Collection | Loại | Vai trò |
| --- | --- | --- |
| `persons` | Vertex | Canonical person: profile (họ tên, giới tính, ngày sinh/mất, nghề nghiệp, v.v.). Một person có thể thuộc nhiều clan. |
| `clan_refs` | Vertex | Tham chiếu nhẹ đến clan PostgreSQL, làm đích cho affiliation edges. |
| `kinships` | Edge | Quan hệ giữa 2 persons: `parent`, `spouse`, `biological_child`, `adopted_child`, `marriage`. |
| `person_clan_affiliations` | Edge | Gắn person vào clan với `kind` (blood_descendant, married_in, adopted_in, imported) và `is_primary`. |
| `person_aliases` | Document | Ánh xạ person ID cũ/đã merge → canonical person ID. |
| `merge_candidates` | Document | Danh sách gợi ý merge person trùng lặp để admin review. |
| `custom_events` | Document | Sự kiện tùy chỉnh theo clan, tham chiếu `person_ids` (canonical). |

---

## 2. Các Tính Năng Đã Triển Khai

### 2.1. Quản lý Bảo mật & Phân quyền (Auth & RBAC)

- **Login bằng SĐT:** Trả về JWT Token (Bearer + HttpOnly cookie).
- **System admin duy nhất:** Được tạo qua script `bootstrap_system_admin.py`. Public registration bị tắt.
- **Clan-level RBAC:** Mỗi user có role trong từng clan (owner > admin > editor > viewer).
- **Dependency Guard:** `ClanViewerDep`, `ClanEditorDep`, `ClanAdminDep` bảo vệ từng endpoint.

### 2.2. Auto-Link & Auto-Create Khi Thêm Person Có SĐT

- Khi tạo person có `phone_number`, hệ thống tự kiểm tra:
  - Nếu SĐT chưa có trong `users` → tạo user mới (password = SĐT, `must_change_password=true`) và tự link `linked_person_id`.
  - Nếu SĐT đã có user nhưng chưa link → tự link.
- Khi xóa person → clear `linked_person_id` trên `clan_members` tương ứng.

### 2.3. Person-Centric API (Thay Thế Members/Relationships Cũ)

Toàn bộ API genealogy giờ là person-centric, không bị khóa vào 1 clan:

- `GET/POST /api/persons` — CRUD person, scoped theo `clan_id` query param.
- `GET/PATCH/DELETE /api/persons/{person_id}` — Chỉ sửa/xóa được khi `can_edit=true`.
- `scope=visible` — Tìm person nhìn thấy được trong tối đa 4 hops từ `anchor_person_id`.

### 2.4. Kinship Management

- `POST /api/kinships` — Tạo quan hệ giữa 2 persons (cần cả hai trong write scope).
- `PATCH/DELETE /api/kinships/{kinship_id}` — Sửa/xóa quan hệ.
- Duplicate detection cho symmetric types (spouse, marriage).

### 2.5. Graph Traversal (AQL thay SQL Recursive CTE)

3 chế độ xem đồ thị sử dụng AQL traversal:

- **Lineage** (`GET /api/graphs/lineage`) — Đồ thị hậu duệ từ person gốc, tối đa 4 cấp.
- **Ancestors** (`GET /api/graphs/ancestors`) — Tổ tiên ngược lên, tối đa 4 cấp.
- **Network** (`GET /api/graphs/network`) — Mạng quan hệ gần, tối đa 4 cấp.

Tất cả trả về `GraphResponse` gồm `persons[]` và `kinships[]` để frontend dựng cây.

### 2.6. Cross-Clan Visibility

- Person có thể thuộc nhiều clan qua `person_clan_affiliations`.
- Traversal cho phép nhìn thấy person ở clan khác nếu kết nối qua kinship trong tối đa 4 hops.
- Person ngoài clan hiện tại là read-only (`can_edit=false`) trừ khi user cũng có quyền ở clan đó.

### 2.7. Merge Candidates (Hybrid-Merge)

- Khi tạo person trùng `phone_number` với person khác → tự tạo `merge_candidate`.
- Admin review qua `/api/merge-candidates`.
- **Approve:** Chọn canonical person, repoint tất cả aliases/affiliations/kinships/custom events về canonical, xóa merged person.
- **Reject:** Đánh dấu không merge.

### 2.8. Thống Kê & Sự Kiện

- **Stats** (`GET /api/graphs/stats`) — Đếm nam/nữ, sống/chết, dâu/rể, phân bổ theo generation.
- **Events** (`GET /api/graphs/events`) — Sinh nhật và ngày giỗ sắp tới.
- Cả hai scoped theo `clan_id`.

### 2.9. Custom Events

- CRUD qua `/api/clans/{clan_id}/custom-events`.
- Mỗi event gắn `person_ids` — phải là person có affiliation với clan.

### 2.10. Export / Import

- `GET /api/clans/{clan_id}/data/export` — Xuất persons + kinships của clan ra JSON.
- `POST /api/clans/{clan_id}/data/import` — Import JSON vào clan (xóa dữ liệu cũ trước).

---

## 3. Kiến Trúc Backend

```
backend/
├── app/
│   ├── core/
│   │   ├── models/         # Domain dataclasses (persons, kinships, graphs, identity, ...)
│   │   ├── ports/          # Protocol interfaces (PersonRepositoryPort, GraphQueryPort, ...)
│   │   └── services/       # Business logic (persons, kinships, graphs, merge_candidates, ...)
│   ├── adapters/
│   │   └── repository/
│   │       ├── arango_*.py # ArangoDB implementations for genealogy
│   │       ├── identity.py # SQLAlchemy implementations for users/clans/clan_members
│   │       ├── unit_of_work.py  # Hybrid UoW: SQL session + ArangoDB client
│   │       └── models/     # SQLAlchemy ORM models (users, clans, clan_members, notifications)
│   ├── entrypoints/
│   │   └── api/
│   │       ├── v1/         # FastAPI routers
│   │       ├── schemas/    # Pydantic request/response models
│   │       └── dependencies.py  # DI: get_uow, ClanViewerDep, etc.
│   └── infrastructure/
│       ├── config.py       # Settings (Postgres + Arango)
│       ├── database.py     # SQLAlchemy engine
│       └── arango.py       # ArangoDB bootstrap (client, collections, graph)
└── main.py                 # FastAPI app factory + lifespan (Postgres + Arango)
```

### Bounded Contexts

- **Identity Context** (PostgreSQL): users, clans, clan_members, notifications, auth, RBAC.
- **Genealogy Context** (ArangoDB): persons, kinships, graphs, merge candidates, custom events, data transfer.

### Cross-Store Consistency

Không có ACID transaction xuyên 2 database. Các operation cross-store (ví dụ: tạo person rồi auto-link user) được thiết kế idempotent với explicit failure handling.
