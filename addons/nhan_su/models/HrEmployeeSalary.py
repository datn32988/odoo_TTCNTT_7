from odoo import models, fields
from odoo import models, fields, api


class HrEmployeeSalary(models.Model):
    _name = 'hr.employee.salary'
    _description = 'Lương nhân viên'
    _order = 'id desc'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(
        string='Mã bảng lương',
        required=True,
        copy=False,
        readonly=True,
        default='New'
    )

    employee_id = fields.Many2one(
        'hr.employee',
        string='Nhân viên',
        required=True
    )

    basic_salary = fields.Float(
        string='Lương cơ bản',
        required=True
    )

    allowance = fields.Float(
        string='Phụ cấp',
        default=0
    )

    total_salary = fields.Float(
        string='Tổng lương',
        compute='_compute_total_salary',
        store=True
    )

    state = fields.Selection(
        [
            ('draft', 'Nháp'),
            ('confirm', 'Xác nhận'),
            ('paid', 'Đã trả')
        ],
        string='Trạng thái',
        default='draft',
        tracking=True
    )
    salary_date = fields.Date(
        string='Ngày chi trả',
        required=True,
        default=fields.Date.context_today
    )

    salary_month = fields.Selection(
        [(str(i), f'Tháng {i}') for i in range(1, 13)],
        string='Kỳ lương (tháng)',
        required=True
    )

    salary_year = fields.Integer(
        string='Năm',
        required=True,
        default=lambda self: fields.Date.today().year
    )


    @api.depends('basic_salary', 'allowance')
    def _compute_total_salary(self):
        for rec in self:
            rec.total_salary = rec.basic_salary + rec.allowance

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code(
                'hr.employee.salary'
            ) or 'SAL'

        if not vals.get('salary_month'):
            vals['salary_month'] = str(fields.Date.today().month)

        return super().create(vals)


