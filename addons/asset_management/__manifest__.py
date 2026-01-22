{
    'name': 'Asset Management',
    'version': '15.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Quản lý tài sản công ty',
    'description': """
        Module quản lý tài sản:
        - Quản lý thông tin tài sản
        - Phân bổ tài sản cho nhân viên
        - Khấu hao tự động hàng tháng
        - Theo dõi lịch sử khấu hao
    """,
    'author': 'Your Company',
    'website': 'https://www.yourcompany.com',
    'depends': ['base', 'nhan_su','mail'],
    'data': [
        'security/ir.model.access.csv',
        'data/cron_depreciation.xml',
        'views/asset_category_views.xml',
        'views/asset_views.xml',
        'views/asset_depreciation_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}