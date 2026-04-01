# Architecture Decision Records (ADRs)

Tài liệu này ghi lại các quyết định kiến trúc quan trọng trong quá trình thiết kế và phát triển ứng dụng Quản Lý Gia Phả.

---

## ADR 001: Lựa chọn Công nghệ Frontend và Backend

**Trạng thái:** Được chấp thuận (Accepted)
**Ngữ cảnh:** Cần một stack công nghệ hiện đại, hiệu năng cao, dễ mở rộng và phù hợp để xây dựng RESTful API cùng với một UI tương tác, xử lý nhiều dữ liệu trực quan.
**Quyết định:**

- Sử dụng **FastAPI (Python)** cho Backend vì tốc độ cao, hỗ trợ tốt Async/Await, validation mạnh mẽ bằng Pydantic và auto-generated Swagger Docs.
- Sử dụng **ReactJS + Next.js / Vite + TailwindCSS (TypeScript)** cho Frontend để tối ưu tốc độ build, đảm bảo type safety và phát triển UI component-based linh hoạt.
**Hệ quả:** Yêu cầu team có kiến thức về Python Async và React hooks. Đảm bảo được trải nghiệm người dùng mượt mà và API response time nhanh.

---

## ADR 002: Thiết kế Cơ sở Dữ liệu Đồ thị bằng Bảng Trung Gian (Junction Table)

**Trạng thái:** Được chấp thuận (Đã sửa đổi so với thiết kế `unions` ban đầu để phù hợp với Gia Phả OS)
**Ngữ cảnh:** Cách tiếp cận lưu trực tiếp `spouse_id` hoặc `parent_union_id` vào bảng `members` vẫn còn hạn chế. Trong thực tế, các mối quan hệ (hôn nhân, con ruột, con nuôi) rất phức tạp và đa chiều (ví dụ: đa thê, đa phu, con chung, con riêng).
**Quyết định:**

- Xây dựng mô hình cơ sở dữ liệu hướng Đồ thị (Graph Database) trên nền Relational DB.
- Chỉ sử dụng 1 bảng trung gian duy nhất: `relationships` chứa `person_a_id`, `person_b_id` và loại quan hệ `type` (gồm: `marriage`, `biological_child`, `adopted_child`).
**Hệ quả:**
- Giải quyết hoàn hảo 100% các edge cases về mối quan hệ trong thực tế.
- Các câu query truy xuất cây gia phả phải xử lý join 2 chiều phức tạp hơn.

---

## ADR 003: Xử lý Truy vấn Dữ liệu Cây Gia phả (PostgreSQL CTEs)

**Trạng thái:** Được chấp thuận (Accepted)
**Ngữ cảnh:** Việc lấy toàn bộ bảng `members` lên RAM của Backend rồi dùng vòng lặp Python để parse ra dạng cây (tree) sẽ gây quá tải bộ nhớ và tốn CPU khi số lượng thành viên lên đến hàng ngàn người.
**Quyết định:**

- Sử dụng sức mạnh của Database (PostgreSQL) thông qua truy vấn đệ quy **WITH RECURSIVE (Common Table Expressions - CTEs)** kết hợp với SQLAlchemy 2.0.
**Hệ quả:** Tối ưu hóa tối đa hiệu suất. Xử lý tốt các logic truy vấn xuôi (Descendants), truy vấn ngược (Ancestors), và truy vấn xung quanh (Nuclear Network) ngay từ tầng Database.

---

## ADR 004: Đóng gói và Môi trường Triển khai (Docker)

**Trạng thái:** Được chấp thuận (Accepted)
**Ngữ cảnh:** Đảm bảo tính nhất quán giữa môi trường Dev của các lập trình viên và môi trường Production trên Server.
**Quyết định:**

- Bắt buộc sử dụng **Docker** và **Docker Compose**.
- Frontend và Backend sẽ chạy trong các container riêng.
- Database PostgreSQL chạy trong một container riêng kèm Volume để lưu trữ dữ liệu vĩnh viễn.
**Hệ quả:** Dễ dàng deploy lên bất kỳ VPS hoặc Cloud provider nào hỗ trợ Docker.

---

## ADR 005: Định danh và Xác thực Dựa Trên Số Điện Thoại (Phone-based Auth & Auto-link)

**Trạng thái:** Được chấp thuận (Accepted)
**Ngữ cảnh:** Không muốn mở trang đăng ký (Public Registration) để tránh rác dữ liệu. Đồng thời, cần một giải pháp giúp người dùng tự động thấy được cây gia phả của mình ngay khi đăng nhập mà không cần Admin gán quyền hay liên kết thủ công.
**Quyết định:**

- Lấy **Số điện thoại (Phone Number)** làm Định danh Duy nhất (Unique Identifier) cho cả bảng `Users` và `Members`.
- **Auto-Create:** Khi một Editor thêm số điện thoại cho một `Member` trong gia phả, hệ thống sẽ ngầm tạo ra một tài khoản đăng nhập (User) gắn liền với số điện thoại đó (mật khẩu mặc định là số điện thoại).
- **Auto-Link:** Bảng `Users` có trường `linked_member_id`. Khi đăng nhập thành công, Frontend lập tức lấy được ID định danh trên bản đồ gia phả của User này.
- **Collision Handling:** Chặn và trả về lỗi cảnh báo rõ ràng (kèm tên chủ cũ) nếu một Editor cố gắng gán một số điện thoại đã tồn tại cho một người mới, tránh xung đột dữ liệu.
**Hệ quả:** Giảm 99% công sức quản lý tài khoản cho Admin. Trải nghiệm người dùng "Viral" tự động, liền mạch. Phải xử lý logic "dọn dẹp" (Xoá User cũ sinh User mới) khi SĐT bị sửa đổi.

---

## ADR 006: Truy Vấn Sơ Đồ Đa Chiều (Multi-directional Graph Queries)

**Trạng thái:** Được chấp thuận (Accepted)
**Ngữ cảnh:** Mô hình truyền thống chỉ cho phép xem gia phả từ một Thuỷ Tổ xuống dưới (Bên Nội). Người dùng hiện đại muốn xem nguồn cội từ cả 2 phía (Bên Nội và Bên Ngoại) tính từ bản thân họ.
**Quyết định:**

- Tách API lấy cây gia phả thành các chế độ xem khác nhau:
  - `GET /api/tree/{id}`: Xem xuôi truyền thống (Descendants).
  - `GET /api/tree/{id}/ancestors`: Xem phả hệ huyết thống hình phễu ngược (Bố Mẹ -> Ông Bà -> Cụ Kỵ) có giới hạn độ sâu (Depth Limit) để bảo vệ hiệu năng.
  - `GET /api/tree/{id}/network`: Xem mạng lưới gia đình hạt nhân xung quanh (BFS Graph Search).
**Hệ quả:** Thúc đẩy tương tác của người dùng. Cần viết các thuật toán BFS và CTE đệ quy ngược rất chặt chẽ để tránh bị Infinite Loop khi xử lý hôn nhân vòng tròn/cận huyết.

---

## ADR 007: Cấm Xoá Tài Khoản Vật Lý Bằng Quyền Admin (Soft-Delete / Block)

**Trạng thái:** Được chấp thuận (Accepted)
**Ngữ cảnh:** Việc Admin xoá hoàn toàn một tài khoản `User` (Hard Delete) có thể gây đứt gãy log thao tác (nếu có sau này) hoặc khiến người dùng thực sự (Member) mất khả năng khôi phục tài khoản.
**Quyết định:**

- Admin không có quyền gọi API `DELETE` user.
- Thay vào đó, thiết kế API `PATCH /api/users/{id}/status` với cờ `is_active=False` để khoá mõm (Block) tài khoản.
**Hệ quả:** Giữ an toàn cho tính toàn vẹn CSDL. Tài khoản chỉ bị Hard-Delete hoàn toàn trong luồng Auto-Cleanup khi Editor cập nhật đổi/xoá SĐT của Member.
