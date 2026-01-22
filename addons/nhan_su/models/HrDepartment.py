from odoo import models, fields

class HrDepartment(models.Model):
    _name = 'hr.department'
    _description = 'Phòng ban'

    name = fields.Char(string='Tên phòng ban', required=True)
    code = fields.Char(string='Mã phòng ban')
    description = fields.Text(string='Mô tả')
