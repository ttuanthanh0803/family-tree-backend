# TỔNG QUAN TÍNH NĂNG BACKEND GIA PHẢ (FAMILY TREE API)

Tài liệu này ghi lại toàn bộ logic nghiệp vụ (Business Logic), các tính năng (Features) và cấu trúc kiến trúc đã được triển khai thành công bằng FastAPI và PostgreSQL để thay thế cho Supabase của dự án `giapha-os`. Hãy dùng file này để cung cấp context cho các session lập trình Frontend tiếp theo.

---

## 1. Cấu trúc Database (Core Schema)

Ứng dụng sử dụng mô hình Đồ thị (Graph Database) thông qua PostgreSQL với 3 bảng chính:

1. **`users` (Tài khoản truy cập)**:
   - Sử dụng `phone_number` làm khóa chính để đăng nhập (Unique).
   - Có cơ chế Phân quyền (`role`: `admin`, `editor`, `member`).
   - Có trường `linked_member_id` trỏ đến bảng `members` để tự động nhận diện tài khoản này là "ai" trong sơ đồ gia phả.

2. **`members` (Thông tin thành viên - Các Node trong Đồ thị)**:
   - Lưu trữ toàn bộ thông tin cá nhân: `full_name`, `gender`, các trường ngày tháng năm sinh/mất (tách rời ngày/tháng/năm để tiện ghi nhận theo âm lịch hoặc thiếu thông tin).
   - Các trường đặc thù: `is_deceased` (đã mất), `is_in_law` (dâu/rể), `birth_order` (thứ tự sinh), `generation` (đời thứ mấy).
   - Chứa trường `phone_number` (Unique) làm cầu nối tự động sinh tài khoản.

3. **`relationships` (Mối quan hệ - Các Edge trong Đồ thị)**:
   - Bảng trung gian kết nối 2 members.
   - Các loại quan hệ (`type`): `marriage` (Hôn nhân), `biological_child` (Con đẻ), `adopted_child` (Con nuôi).
   - Thiết kế này giải quyết triệt để các bài toán khó: Nhiều vợ/nhiều chồng (tái giá), con chung/con riêng.

---

## 2. Các Tính Năng Đã Triển Khai (Features)

### 2.1. Quản lý Bảo mật & Phân quyền (Auth & RBAC)

- **Login bằng SĐT:** Trả về JWT Token.
- **Admin duy nhất:** Tính năng tự do đăng ký (`/api/auth/register`) bị khoá public. Chỉ người đăng ký đầu tiên trên DB trống mới được làm Admin.
- **Dependency Guard:** Đã viết sẵn các hàm `require_admin`, `require_editor_or_admin`, `require_member` để bảo vệ từng Endpoint.

### 2.2. Tính Năng "Tự Động Hóa" Đăng Nhập Bằng SĐT (Auto-Link & Auto-Create)

Đây là "Killer Feature" của dự án:

- **Ngăn chặn trùng SĐT:** Khi Editor thêm Member, nếu SĐT bị trùng, API báo lỗi tiếng Việt cụ thể (Trùng người hay bị người khác chiếm số).
- **Auto-Link (Admin tạo Editor):** Khi Admin cấp tài khoản User cho một SĐT. Nếu số điện thoại đó chưa có, hệ thống tạo mới và tự quét xem SĐT này thuộc về Member nào trong sơ đồ để nối `linked_member_id` vào tài khoản đó. Nếu SĐT đó **đã có tài khoản User (do được tạo ngầm trước đó)**, hệ thống sẽ báo lỗi và nhắc nhở Admin vào danh sách User để tìm và đổi Role thay vì tạo mới.
- **Auto-Create (Editor tạo Member):** Khi Editor điền SĐT cho cháu/con mình. Hệ thống ngầm tạo ngay 1 tài khoản User cho SĐT đó (Pass mặc định là chính số điện thoại, Role: `member`), và tự động link tài khoản này vào Node của đứa cháu đó. Khi người cháu đăng nhập vào, sẽ tự thấy cây gia phả của mình mà không cần ai xét duyệt.
- **Auto-Cleanup:** Khi Editor sửa/đổi SĐT của một Member, tài khoản User mang SĐT cũ sẽ bị `DELETE` tự động để dọn dẹp data, và sinh User cho SĐT mới.

### 2.3. Hỗ trợ Đa dạng Sơ Đồ Cây (Tree CTE Queries)

Thay vì chỉ tải 1 cây từ tổ tiên xuống, Backend cung cấp 3 bộ API mạnh mẽ sử dụng PostgreSQL `WITH RECURSIVE`:

- **Descendants Tree (`/api/tree/{id}`):** Lấy cây từ cụ Tổ truyền xuống con cháu (Gia phả truyền thống).
- **Ancestors Pedigree (`/api/tree/{id}/ancestors`):** Lấy Cây Nguồn Cội. Lấy bản thân người đăng nhập làm gốc, tỏa ngược lên trên lấy Bố Mẹ -> Ông Bà Nội/Ngoại -> Cố/Cụ 2 bên. (Depth = 4).
- **Nuclear Network (`/api/tree/{id}/network`):** Mạng lưới hạt nhân. Lấy bản thân làm gốc tỏa ra 2 thế hệ xung quanh (Vợ chồng, con cái, anh em ruột, thông gia).

### 2.4. Thống Kê & Sự Kiện (Stats & Events)

- **Thống kê (`/api/stats/`):** Tự động đếm bằng SQL các chỉ số: Số nam/nữ, số người sống/chết, số dâu/rể, và phân bổ tỷ lệ người theo từng Thế Hệ (Generation).
- **Sự kiện (`/api/events/`):** Trích xuất danh sách sinh nhật và ngày mất của thành viên để Frontend kết hợp với thư viện `lunar-javascript` tính ngày Giỗ âm lịch.

### 2.5. Sao Lưu & Phục Hồi (Export / Import JSON)

- Cho phép Admin gọi `/api/data/export` để trích xuất toàn bộ Node và Edge ra một file JSON dạng Backup.
- Gọi `/api/data/import` để ghi đè (xóa toàn bộ bảng cũ) và khôi phục CSDL từ file JSON.

---

## 3. Lời Khuyên Cho Session Frontend Tiếp Theo

Khi bắt đầu session mới, bạn hãy yêu cầu AI đọc file này và làm theo các bước sau:

1. Tạo một thư mục Frontend mới (hoặc sử dụng thư mục `giapha-os` hiện có).
2. Xoá bỏ hoàn toàn thư viện `supabase` (cả `@supabase/supabase-js` và `@supabase/ssr`).
3. Cài đặt `axios` và `js-cookie` để quản lý Axios Interceptor.
4. Cấu hình Axios để tự động gắn `Authorization: Bearer <token>` vào mọi request.
5. Viết lại các hàm ở thư mục `app/actions` hoặc chuyển thành `React Query` (SWR) để gọi thẳng vào API `http://localhost:8000/api/...`.
6. Chú ý tận dụng `linked_member_id` được trả về từ thông tin User (`/api/users/me`) để làm mốc gọi các API `ancestors` hoặc `network` phù hợp nhất.
