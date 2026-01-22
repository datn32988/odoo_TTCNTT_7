from odoo import models, fields
class HrJob(models.Model):
    _name = 'hr.job'
    _description = 'Chức vụ'

    name = fields.Char(string='Tên chức vụ', required=True)
    code = fields.Char(string='Mã chức vụ')
    description = fields.Text(string='Mô tả')
