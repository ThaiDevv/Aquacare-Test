export interface Portal {
  path: string;
  name: string;
  description: string;
}

export const portals: readonly Portal[] = [
  {
    path: '/farmer',
    name: 'Người nuôi',
    description: 'Giám sát và quản lý ao nuôi thủy sản.',
  },
  {
    path: '/admin',
    name: 'Quản trị',
    description: 'Quản trị và cấu hình hệ thống AquaCare.',
  },
  {
    path: '/warehouse',
    name: 'Kho',
    description: 'Quản lý kho và thiết bị.',
  },
  {
    path: '/installation',
    name: 'KTV lắp đặt',
    description: 'Quản lý công việc lắp đặt thiết bị.',
  },
  {
    path: '/maintenance',
    name: 'KTV bảo trì',
    description: 'Theo dõi và bảo trì thiết bị.',
  },
  {
    path: '/support',
    name: 'CSKH',
    description: 'Hỗ trợ và chăm sóc khách hàng.',
  },
];