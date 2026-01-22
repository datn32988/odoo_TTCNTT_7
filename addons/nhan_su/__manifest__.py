# -*- coding: utf-8 -*-
{
   'name': 'Quản lý nhân sự',


    'summary': """
        Short (1 phrase/line) summary of the module's purpose, used as
        subtitle on modules listing or apps.openerp.com""",

    'description': """
        Long description of module's purpose
    """,

    'author': "My Company",
    'website': "http://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '0.1',

    # any module necessary for this one to work correctly
    'depends': ['base', 'mail'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        
        # 1. Tải các file định nghĩa Action và Form/Tree trước
        'views/hr_views.xml',
        'views/hr_contract_views.xml',
        'views/hr_salary_rule_views.xml',
        'views/hr_salary_line_views.xml',
        'views/hr_leave_views.xml',
        'views/hr_resignation_views.xml',
        
        # 2. Tải file Menu cuối cùng (vì menu cần gọi đến Action đã tạo ở trên)
        'views/hr_menu.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
}
