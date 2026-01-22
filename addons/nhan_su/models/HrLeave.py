
from odoo import models, fields

class HrLeave(models.Model):
    _name = 'hr.leave'
    _description = 'Nghỉ phép'

    employee_id = fields.Many2one(
        'hr.employee', string='Nhân viên', required=True
    )

    leave_type = fields.Selection([
        ('annual', 'Phép năm'),
        ('sick', 'Nghỉ ốm'),
        ('unpaid', 'Không lương'),
    ], string='Loại nghỉ', required=True)

    start_date = fields.Date(string='Từ ngày', required=True)
    end_date = fields.Date(string='Đến ngày', required=True)

    reason = fields.Text(string='Lý do')

    state = fields.Selection([
        ('draft', 'Nháp'),
        ('approved', 'Đã duyệt'),
        ('rejected', 'Từ chối'),
    ], default='draft', string='Trạng thái')
