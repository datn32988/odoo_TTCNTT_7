# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import datetime

class Asset(models.Model):
    _name = 'asset.asset'
    _description = 'Tài sản'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'purchase_date desc, name'

    # Thông tin cơ bản
    name = fields.Char(string='Tên tài sản', required=True, tracking=True)
    code = fields.Char(string='Mã tài sản', required=True, copy=False, tracking=True)
    category_id = fields.Many2one(
        'asset.category',
        string='Loại tài sản',
        required=True,
        tracking=True
    )
    description = fields.Text(string='Mô tả')

    # Thông tin mua sắm
    purchase_date = fields.Date(string='Ngày mua', required=True, tracking=True)
    purchase_price = fields.Float(
        string='Giá mua',
        required=True,
        tracking=True,
        help='Giá mua ban đầu của tài sản'
    )

    # Tình trạng và vị trí
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('active', 'Đang sử dụng'),
        ('maintenance', 'Bảo trì'),
        ('broken', 'Hỏng'),
        ('disposed', 'Đã thanh lý'),
    ], string='Tình trạng', default='draft', required=True, tracking=True)

    location = fields.Char(string='Vị trí', tracking=True)

    # Người sử dụng
    employee_id = fields.Many2one(
        'hr.employee',
        string='Người sử dụng',
        tracking=True,
        domain=[('state', '=', 'working')]
    )
    department_id = fields.Many2one(
        'hr.department',
        string='Phòng ban',
        related='employee_id.department_id',
        store=True,
        readonly=True
    )

    # Thông tin thanh lý
    disposal_date = fields.Date(string='Ngày thanh lý', tracking=True)
    disposal_price = fields.Float(string='Giá thanh lý', tracking=True)
    disposal_reason = fields.Text(string='Lý do thanh lý')

    # Khấu hao
    depreciation_ids = fields.One2many(
        'asset.depreciation',
        'asset_id',
        string='Lịch sử khấu hao'
    )
    current_value = fields.Float(
        string='Giá trị hiện tại',
        compute='_compute_current_value',
        store=True,
        help='Giá trị sau khấu hao'
    )
    total_depreciation = fields.Float(
        string='Tổng khấu hao',
        compute='_compute_current_value',
        store=True
    )
    depreciation_rate = fields.Float(
        string='Tỷ lệ khấu hao (%/tháng)',
        related='category_id.depreciation_rate',
        readonly=True
    )

    # Thống kê
    age_months = fields.Integer(
        string='Tuổi (tháng)',
        compute='_compute_age_months'
    )

    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        default=lambda self: self.env.company
    )

    _sql_constraints = [
        ('code_unique', 'unique(code, company_id)', 'Mã tài sản phải là duy nhất trong công ty!')
    ]

    @api.depends('depreciation_ids.amount', 'purchase_price')
    def _compute_current_value(self):
        """Tính giá trị hiện tại sau khấu hao"""
        for record in self:
            total_depreciation = sum(record.depreciation_ids.mapped('amount'))
            record.total_depreciation = total_depreciation
            record.current_value = record.purchase_price - total_depreciation

    @api.depends('purchase_date')
    def _compute_age_months(self):
        """Tính tuổi tài sản theo tháng"""
        for record in self:
            if record.purchase_date:
                today = fields.Date.today()
                delta = (today.year - record.purchase_date.year) * 12 + \
                       (today.month - record.purchase_date.month)
                record.age_months = max(0, delta)
            else:
                record.age_months = 0

    @api.constrains('purchase_price')
    def _check_purchase_price(self):
        """Kiểm tra giá mua phải dương"""
        for record in self:
            if record.purchase_price <= 0:
                raise ValidationError('Giá mua phải lớn hơn 0!')

    @api.constrains('disposal_date', 'purchase_date')
    def _check_disposal_date(self):
        """Kiểm tra ngày thanh lý phải sau ngày mua"""
        for record in self:
            if record.disposal_date and record.purchase_date:
                if record.disposal_date < record.purchase_date:
                    raise ValidationError('Ngày thanh lý phải sau ngày mua!')

    @api.constrains('disposal_price')
    def _check_disposal_price(self):
        """Kiểm tra giá thanh lý"""
        for record in self:
            if record.disposal_price and record.disposal_price < 0:
                raise ValidationError('Giá thanh lý không được âm!')

    def action_activate(self):
        """Kích hoạt tài sản để sử dụng"""
        for record in self:
            if record.state == 'draft':
                record.state = 'active'
                record.message_post(body='Tài sản đã được kích hoạt sử dụng')

    def action_maintenance(self):
        """Chuyển sang trạng thái bảo trì"""
        for record in self:
            if record.state in ['active', 'broken']:
                record.state = 'maintenance'
                record.message_post(body='Tài sản đang được bảo trì')

    def action_broken(self):
        """Đánh dấu tài sản bị hỏng"""
        for record in self:
            if record.state in ['active', 'maintenance']:
                record.state = 'broken'
                record.message_post(body='Tài sản đã bị hỏng')

    def action_dispose(self):
        """Thanh lý tài sản"""
        for record in self:
            if record.state != 'disposed':
                record.write({
                    'state': 'disposed',
                    'disposal_date': fields.Date.today(),
                    'employee_id': False,
                })
                record.message_post(body='Tài sản đã được thanh lý')

    def action_back_to_active(self):
        """Đưa tài sản trở lại sử dụng"""
        for record in self:
            if record.state in ['maintenance', 'broken']:
                record.state = 'active'
                record.message_post(body='Tài sản đã được đưa trở lại sử dụng')

    @api.onchange('employee_id')
    def _onchange_employee_id(self):
        """Tự động cập nhật vị trí khi gán nhân viên"""
        if self.employee_id:
            if self.employee_id.department_id:
                self.location = f"Phòng {self.employee_id.department_id.name}"

    @api.model
    def create(self, vals):
        """Override create để gửi thông báo"""
        asset = super(Asset, self).create(vals)
        asset.message_post(
            body=f'Tài sản mới được tạo: {asset.name} ({asset.code})',
            subject='Tài sản mới'
        )
        return asset

    def write(self, vals):
        """Override write để theo dõi thay đổi người sử dụng"""
        if 'employee_id' in vals:
            for record in self:
                old_employee = record.employee_id
                result = super(Asset, record).write(vals)
                new_employee = record.employee_id
                
                if old_employee != new_employee:
                    if new_employee:
                        record.message_post(
                            body=f'Tài sản được gán cho: {new_employee.name}',
                            subject='Cập nhật người sử dụng'
                        )
                    else:
                        record.message_post(
                            body='Tài sản được thu hồi',
                            subject='Cập nhật người sử dụng'
                        )
                return result
        return super(Asset, self).write(vals)

    def name_get(self):
        """Hiển thị tên với mã tài sản"""
        result = []
        for record in self:
            name = f'[{record.code}] {record.name}'
            result.append((record.id, name))
        return result