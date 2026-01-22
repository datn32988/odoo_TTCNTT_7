from odoo import models, fields
class HrEmployee(models.Model):
    _name = 'hr.employee'
    _description = 'Nhân viên'

    employee_code = fields.Char(string='Mã nhân viên', required=True)
    name = fields.Char(string='Họ và tên', required=True)

    department_id = fields.Many2one(
        'hr.department', string='Phòng ban'
    )
    job_id = fields.Many2one(
        'hr.job', string='Chức vụ'
    )

    email = fields.Char(string='Email')
    phone = fields.Char(string='Số điện thoại')

    join_date = fields.Date(string='Ngày vào làm')

    state = fields.Selection([
        ('working', 'Đang làm việc'),
        ('resigned', 'Đã nghỉ việc')
    ], string='Trạng thái', default='working')

    department_id = fields.Many2one(
        'hr.department', string='Phòng ban'
    )
    job_id = fields.Many2one(
        'hr.job', string='Chức vụ'
    )
    contract_ids = fields.One2many(
    'hr.contract', 'employee_id', string='Hợp đồng'
    )

    salary_ids = fields.One2many(
        'hr.employee.salary',
        'employee_id',
        string='Lịch sử lương'
    )
    leave_ids = fields.One2many(
        'hr.leave', 'employee_id', string='Nghỉ phép'
    )

    resignation_ids = fields.One2many(
        'hr.resignation', 'employee_id', string='Nghỉ việc'
    )

    state = fields.Selection([
        ('working', 'Đang làm việc'),
        ('resigned', 'Đã nghỉ việc'),
    ], default='working', string='Trạng thái')
