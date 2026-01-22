from odoo import models, fields

class HrContract(models.Model):
    _name = 'hr.contract'
    _description = 'Hợp đồng lao động'

    name = fields.Char(string='Số hợp đồng', required=True)
    employee_id = fields.Many2one(
        'hr.employee', string='Nhân viên', required=True, ondelete='cascade'
    )

    contract_type = fields.Selection([
        ('trial', 'Thử việc'),
        ('fixed', 'Có thời hạn'),
        ('unlimited', 'Không thời hạn'),
    ], string='Loại hợp đồng', required=True)

    start_date = fields.Date(string='Ngày bắt đầu', required=True)
    end_date = fields.Date(string='Ngày kết thúc')

    basic_salary = fields.Float(string='Lương cơ bản', required=True)

    state = fields.Selection([
        ('draft', 'Nháp'),
        ('active', 'Đang hiệu lực'),
        ('expired', 'Hết hạn'),
        ('terminated', 'Chấm dứt'),
    ], default='draft', string='Trạng thái')
