# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class AssetAudit(models.Model):
    _name = 'asset.audit'
    _description = 'Kiểm toán tài sản'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'audit_date desc'
    
    name = fields.Char(
        string='Mã kiểm toán',
        required=True,
        copy=False,
        readonly=True,
        default='New'
    )
    
    audit_date = fields.Date(
        string='Ngày kiểm toán',
        required=True,
        default=fields.Date.context_today
    )
    
    auditor_id = fields.Many2one(
        'hr.employee',
        string='Kiểm toán viên',
        required=True,
    )
    
    department_id = fields.Many2one(
        'hr.department',
        string='Phòng ban kiểm toán',
        required=True
    )
    
    audit_type = fields.Selection([
        ('routine', 'Định kỳ'),
        ('random', 'Ngẫu nhiên'),
        ('special', 'Đặc biệt')
    ], string='Loại kiểm toán', default='routine', required=True)
    
    # Chi tiết kiểm toán
    audit_line_ids = fields.One2many(
        'asset.audit.line',
        'audit_id',
        string='Chi tiết kiểm toán'
    )
    
    # Kết quả tổng hợp
    total_assets = fields.Integer(
        string='Tổng số tài sản',
        compute='_compute_audit_results'
    )
    verified_assets = fields.Integer(
        string='Số TS xác nhận',
        compute='_compute_audit_results'
    )
    missing_assets = fields.Integer(
        string='Số TS thiếu',
        compute='_compute_audit_results'
    )
    damaged_assets = fields.Integer(
        string='Số TS hư hỏng',
        compute='_compute_audit_results'
    )
    
    verification_rate = fields.Float(
        string='Tỷ lệ xác nhận (%)',
        compute='_compute_audit_results'
    )
    
    findings = fields.Text(string='Phát hiện kiểm toán')
    recommendations = fields.Text(string='Kiến nghị')
    
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('in_progress', 'Đang tiến hành'),
        ('completed', 'Hoàn thành'),
        ('approved', 'Đã phê duyệt')
    ], string='Trạng thái', default='draft', tracking=True)
    
    @api.depends('audit_line_ids')
    def _compute_audit_results(self):
        for rec in self:
            lines = rec.audit_line_ids
            rec.total_assets = len(lines)
            rec.verified_assets = len(lines.filtered(lambda l: l.status == 'verified'))
            rec.missing_assets = len(lines.filtered(lambda l: l.status == 'missing'))
            rec.damaged_assets = len(lines.filtered(lambda l: l.status == 'damaged'))
            rec.verification_rate = (rec.verified_assets / rec.total_assets * 100) if rec.total_assets else 0
    
    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code(
                'asset.audit'
            ) or 'AUD'
        return super().create(vals)
    
    def action_start_audit(self):
        # Tự động tạo các dòng kiểm toán từ tài sản của phòng ban
        assets = self.env['asset.asset'].search([
            ('department_id', '=', self.department_id.id),
            ('state', 'in', ['active', 'maintenance'])
        ])
        
        audit_lines = []
        for asset in assets:
            audit_lines.append((0, 0, {
                'asset_id': asset.id,
                'expected_location': asset.location,
                'expected_user': asset.employee_id.name
            }))
        
        self.write({
            'audit_line_ids': audit_lines,
            'state': 'in_progress'
        })

    def action_complete_audit(self):
        for rec in self:
            if not rec.audit_line_ids:
                raise ValidationError(
                     _('Không thể hoàn thành kiểm toán khi chưa có tài sản.')
                )
            rec.state = 'completed'


    def action_approve(self):
        for rec in self:
            if rec.state != 'completed':
                raise ValidationError(
                    _('Chỉ có thể phê duyệt khi kiểm toán đã hoàn thành.')
                )
            rec.state = 'approved'


class AssetAuditLine(models.Model):
    _name = 'asset.audit.line'
    _description = 'Chi tiết kiểm toán tài sản'
    
    audit_id = fields.Many2one('asset.audit', string='Kiểm toán')
    
    asset_id = fields.Many2one(
        'asset.asset',
        string='Tài sản',
        required=True
    )
    
    # Thông tin dự kiến
    expected_location = fields.Char(string='Vị trí dự kiến')
    expected_user = fields.Char(string='Người sử dụng dự kiến')
    
    # Thông tin thực tế
    actual_location = fields.Char(string='Vị trí thực tế')
    actual_user = fields.Char(string='Người sử dụng thực tế')
    
    status = fields.Selection([
        ('verified', 'Xác nhận'),
        ('missing', 'Thiếu'),
        ('damaged', 'Hư hỏng'),
        ('moved', 'Di chuyển')
    ], string='Trạng thái', default='verified')
    
    condition = fields.Selection([
        ('good', 'Tốt'),
        ('normal', 'Bình thường'),
        ('poor', 'Kém'),
        ('broken', 'Hỏng')
    ], string='Tình trạng')
    
    notes = fields.Text(string='Ghi chú')
    
    @api.onchange('status')
    def _onchange_status(self):
        if self.status == 'verified' and self.asset_id:
            self.actual_location = self.asset_id.location
            self.actual_user = self.asset_id.employee_id.name
            self.condition = 'good'