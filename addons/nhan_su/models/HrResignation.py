
from odoo import models, fields

class HrResignation(models.Model):
    _name = 'hr.resignation'
    _description = 'Nghỉ việc'

    employee_id = fields.Many2one(
        'hr.employee', string='Nhân viên', required=True
    )

    resignation_date = fields.Date(
        string='Ngày nghỉ việc', required=True
    )
    reason = fields.Text(string='Lý do')

    state = fields.Selection([
        ('draft', 'Nháp'),
        ('approved', 'Đã duyệt'),
    ], default='draft', string='Trạng thái')
