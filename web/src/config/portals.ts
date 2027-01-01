export interface Portal {
  path: string;
  name: string;
  description: string;
  /** Trình tự công việc của vai trò, theo mục 3.2.6 của SRS. */
  jobs: readonly { title: string; detail: string }[];
}

export const portals: readonly Portal[] = [
  {
    path: '/farmer',
    name: 'Người nuôi',
    description: 'Giám sát và quản lý ao nuôi thủy sản.',
    jobs: [],
  },
  {
    path: '/admin',
    name: 'Quản trị',
    description: 'Quản trị và cấu hình hệ thống AquaCare.',
    jobs: [
      { title: 'Duyệt đơn hàng', detail: 'Đơn hợp lệ được chuyển sang kho để đóng gói.' },
      { title: 'Quản lý số serial và MAC', detail: 'Nhập lô bo mạch mới, chặn mã trùng và theo dõi vòng đời từng bo.' },
      { title: 'Phân công nhân sự', detail: 'Giao việc cho kỹ thuật viên lắp đặt và kỹ thuật viên bảo trì.' },
      { title: 'Phát hành firmware', detail: 'Tải lên bản cập nhật và theo dõi bo nào đã nhận.' },
      { title: 'Theo dõi vận hành', detail: 'Số ao đang trực tuyến, đơn hàng và tiến độ xử lý phiếu.' },
    ],
  },
  {
    path: '/warehouse',
    name: 'Kho',
    description: 'Quản lý kho và thiết bị.',
    jobs: [
      { title: 'Nhận đơn đã duyệt', detail: 'Danh sách đơn đang chờ đóng gói.' },
      { title: 'Quét mã từng thiết bị', detail: 'Đối chiếu serial và MAC với đơn. Quét nhầm loại sẽ báo ngay.' },
      { title: 'Chốt đóng gói', detail: 'Chỉ chốt được khi đã quét đủ và đúng mọi thiết bị trong đơn.' },
      { title: 'Bàn giao cho lắp đặt', detail: 'Mã thiết bị gắn với đơn để tra bảo hành về sau.' },
    ],
  },
  {
    path: '/installation',
    name: 'KTV lắp đặt',
    description: 'Quản lý công việc lắp đặt thiết bị.',
    jobs: [
      { title: 'Nhận việc trong ngày', detail: 'Địa chỉ trại, liên hệ khách và danh sách thiết bị mang theo.' },
      { title: 'Lắp tại ao', detail: 'Cắm cảm biến, đặt camera nhìn thẳng xuống và khoanh vùng ăn cùng khách.' },
      { title: 'Kiểm tra tín hiệu', detail: 'Kết nối WiFi và chờ bo gửi tín hiệu đầu tiên.' },
      { title: 'Nghiệm thu', detail: 'Bàn giao cho khách và bắt đầu tính bảo hành.' },
    ],
  },
  {
    path: '/maintenance',
    name: 'KTV bảo trì',
    description: 'Theo dõi và bảo trì thiết bị.',
    jobs: [
      { title: 'Nhận phiếu sửa chữa', detail: 'Triệu chứng khách mô tả kèm lịch sử bảo hành của thiết bị.' },
      { title: 'Chẩn đoán', detail: 'Xem trạng thái kết nối và phiên bản firmware, ghi lại nguyên nhân.' },
      { title: 'Sửa hoặc thay thế', detail: 'Hiệu chuẩn, thay đầu dò, hoặc đổi bo mà vẫn giữ dữ liệu cũ của ao.' },
      { title: 'Đóng phiếu', detail: 'Cần có nguyên nhân và cách xử lý trước khi đóng.' },
    ],
  },
  {
    path: '/support',
    name: 'CSKH',
    description: 'Hỗ trợ và chăm sóc khách hàng.',
    jobs: [
      { title: 'Nhận yêu cầu', detail: 'Mỗi yêu cầu do một người giữ, tránh trả lời chồng chéo.' },
      { title: 'Tra cứu', detail: 'Xem nhanh đơn hàng và phiếu bảo hành của khách.' },
      { title: 'Trả lời khách', detail: 'Lịch sử trao đổi hiện trong tài khoản của khách.' },
      { title: 'Chuyển kỹ thuật', detail: 'Lỗi phần cứng được chuyển thành phiếu bảo trì.' },
    ],
  },
];
