{
    'name': 'Quản lý Tài chính Công ty',
    'version': '15.0.1.0.0',
    'category': 'Finance',
    'summary': 'Quản lý ngân sách vốn, kiểm toán, báo cáo tài chính tích hợp',
    'description': """
        Module quản lý tài chính tích hợp từ quản lý tài sản và nhân sự
        - Quản lý ngân sách vốn
        - Kiểm toán tài sản
        - Báo cáo tài chính hàng tháng
        - Tích hợp với module tài sản và nhân sự
    """,
    'author': 'Your Company',
    'website': 'https://yourcompany.com',
    'depends': [
        'base',
        'asset_management',
        'nhan_su',
        'account',
    ],
    'data': [
        'security/financial_security.xml',
        'security/ir.model.access.csv',
        'data/sequence_data.xml',
        'views/budget_views.xml',
        'views/audit_views.xml',
        'views/report_views.xml',
        'views/integrated_views.xml',

        'views/menu.xml',                    # ✅ MENU CUỐI
        'reports/financial_report_template.xml',
    ],

    'demo': [],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}