from odoo import models, fields

class HrSalaryRule(models.Model):
    _name = 'hr.salary.rule'
    _description = 'Danh mục lương'

    name = fields.Char(string='Tên', required=True)

    rule_type = fields.Selection([
        ('salary', 'Lương'),
        ('allowance', 'Phụ cấp'),
        ('deduction', 'Khấu trừ'),
    ], string='Loại', required=True)

    description = fields.Text(string='Mô tả')
