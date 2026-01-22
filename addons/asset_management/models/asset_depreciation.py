# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import datetime, timedelta
import logging

_logger = logging.getLogger(__name__)

class AssetDepreciation(models.Model):
    _name = 'asset.depreciation'
    _description = 'Khấu hao tài sản'
    _order = 'depreciation_date desc'

    asset_id = fields.Many2one(
        'asset.asset',
        string='Tài sản',
        required=True,
        ondelete='cascade'
    )
    asset_code = fields.Char(
        string='Mã tài sản',
        related='asset_id.code',
        store=True,
        readonly=True
    )
    category_id = fields.Many2one(
        'asset.category',
        string='Loại tài sản',
        related='asset_id.category_id',
        store=True,
        readonly=True
    )
    
    depreciation_date = fields.Date(
        string='Ngày khấu hao',
        required=True,
        default=fields.Date.today
    )
    amount = fields.Float(
        string='Số tiền khấu hao',
        required=True,
        compute='_compute_depreciation_amount',
        store=True,
        readonly=False,  # Cho phép chỉnh sửa thủ công
        help='Số tiền khấu hao trong kỳ này'
    )
    rate = fields.Float(
        string='Tỷ lệ khấu hao (%)',
        compute='_compute_depreciation_amount',
        store=True,
        readonly=False,  # Cho phép chỉnh sửa
        help='Tỷ lệ khấu hao áp dụng'
    )
    
    value_before = fields.Float(
        string='Giá trị trước khấu hao',
        compute='_compute_values',
        store=True,
        readonly=True,
        help='Giá trị tài sản trước khi khấu hao'
    )
    value_after = fields.Float(
        string='Giá trị sau khấu hao',
        compute='_compute_values',
        store=True,
        readonly=True,
        help='Giá trị tài sản sau khi khấu hao'
    )
    
    note = fields.Text(string='Ghi chú')
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('posted', 'Đã ghi nhận'),
        ('cancelled', 'Đã hủy'),
    ], string='Trạng thái', default='draft', required=True)
    
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        default=lambda self: self.env.company
    )

    @api.depends('asset_id', 'depreciation_date')
    def _compute_depreciation_amount(self):
        """Tự động tính toán số tiền và tỷ lệ khấu hao"""
        for record in self:
            if record.asset_id and record.depreciation_date:
                # Lấy tỷ lệ khấu hao từ loại tài sản
                if not record.rate:
                    record.rate = record.asset_id.category_id.depreciation_rate or 2.0
                
                # Tính số tiền khấu hao
                if not record.amount:
                    current_value = record.asset_id.current_value
                    record.amount = current_value * (record.rate / 100)
                    # Không cho âm
                    if record.amount < 0:
                        record.amount = 0
            else:
                record.rate = 0.0
                record.amount = 0.0

    @api.depends('asset_id', 'amount')
    def _compute_values(self):
        """Tính giá trị trước/sau khấu hao"""
        for record in self:
            if record.asset_id:
                record.value_before = record.asset_id.current_value
                record.value_after = record.value_before - record.amount
            else:
                record.value_before = 0.0
                record.value_after = 0.0

    @api.constrains('amount')
    def _check_amount(self):
        """Kiểm tra số tiền khấu hao"""
        for record in self:
            if record.amount < 0:
                raise ValidationError('Số tiền khấu hao không được âm!')
            if record.asset_id and record.amount > record.asset_id.current_value:
                raise ValidationError(
                    f'Số tiền khấu hao ({record.amount:,.0f}) không được lớn hơn '
                    f'giá trị hiện tại của tài sản ({record.asset_id.current_value:,.0f})!'
                )

    # ========== CRON JOB VÀ TỰ ĐỘNG KHẤU HAO ==========
    
    @api.model
    def auto_calculate_depreciation(self):
        """
        Hàm tự động tính khấu hao cho tất cả tài sản
        Được gọi bởi cron job hàng tháng
        """
        _logger.info('=== BẮT ĐẦU TÍNH KHẤU HAO TỰ ĐỘNG ===')
        
        # Lấy ngày hiện tại
        today = fields.Date.today()
        target_date = today.replace(day=1)  # Ngày 1 của tháng
        
        # Lấy tất cả tài sản đang hoạt động
        assets = self.env['asset.asset'].search([
            ('state', 'in', ['active', 'maintenance']),
            ('current_value', '>', 0),
            ('purchase_date', '<=', today)  # Chỉ tài sản đã mua
        ])
        
        _logger.info(f'Tìm thấy {len(assets)} tài sản cần khấu hao')
        
        created_count = 0
        error_count = 0
        
        for asset in assets:
            try:
                # Kiểm tra xem tháng này đã khấu hao chưa
                existing = self.search([
                    ('asset_id', '=', asset.id),
                    ('depreciation_date', '=', target_date),
                    ('state', '!=', 'cancelled')
                ], limit=1)
                
                if existing:
                    _logger.info(f'⚠️ Tài sản {asset.code} đã được khấu hao tháng {today.month}/{today.year}')
                    continue
                
                # Tính giá trị khấu hao
                depreciation_rate = asset.category_id.depreciation_rate or 2.0
                current_value = asset.current_value
                
                if current_value <= 0 or depreciation_rate <= 0:
                    _logger.info(f'⏭️ Bỏ qua {asset.code}: Giá trị hiện tại = 0 hoặc tỷ lệ = 0')
                    continue
                
                depreciation_amount = current_value * (depreciation_rate / 100)
                
                # Đảm bảo không khấu hao quá giá trị hiện tại
                depreciation_amount = min(depreciation_amount, current_value)
                
                if depreciation_amount > 0:
                    # Tạo bản ghi khấu hao
                    depreciation = self.create({
                        'asset_id': asset.id,
                        'depreciation_date': target_date,
                        'amount': depreciation_amount,
                        'rate': depreciation_rate,
                        'value_before': current_value,
                        'value_after': current_value - depreciation_amount,
                        'note': f'Khấu hao tự động tháng {today.month}/{today.year}',
                        'state': 'posted'
                    })
                    
                    created_count += 1
                    _logger.info(
                        f'✅ Đã tạo khấu hao cho {asset.code}: '
                        f'{depreciation_amount:,.0f} VNĐ ({depreciation_rate}%)'
                    )
                    
                    # Cập nhật giá trị tài sản
                    asset._compute_current_value()
                    
            except Exception as e:
                error_count += 1
                _logger.error(f'❌ Lỗi khi khấu hao tài sản {asset.code}: {str(e)}')
                continue
        
        _logger.info(f'=== HOÀN THÀNH: Đã tạo {created_count} bản ghi, {error_count} lỗi ===')
        
        # Gửi thông báo
        if created_count > 0:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Khấu hao tự động hoàn thành',
                    'message': f'Đã tạo {created_count} bản ghi khấu hao cho {len(assets)} tài sản',
                    'sticky': True,
                    'type': 'success'
                }
            }
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Khấu hao tự động',
                'message': 'Không có tài sản nào cần khấu hao',
                'sticky': False,
                'type': 'warning'
            }
        }

    # ========== PHƯƠNG THỨC THỦ CÔNG ==========
    
    def action_create_manual_depreciation(self):
        """Tạo khấu hao thủ công cho tài sản"""
        self.ensure_one()
        
        action = {
            'name': f'Tạo khấu hao cho {self.asset_id.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'asset.depreciation',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_asset_id': self.asset_id.id,
                'default_depreciation_date': fields.Date.today(),
                'default_rate': self.asset_id.category_id.depreciation_rate,
                'default_amount': self.asset_id.current_value * (self.asset_id.category_id.depreciation_rate / 100),
            }
        }
        return action

    @api.model
    def create_manual_depreciation_wizard(self):
        """Mở wizard tạo khấu hao thủ công"""
        return {
            'name': 'Tạo khấu hao thủ công',
            'type': 'ir.actions.act_window',
            'res_model': 'asset.depreciation',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_state': 'draft',
            }
        }

    # ========== OVERRIDE METHODS ==========
    
    @api.model
    def create(self, vals):
        """Override create để tự động tính toán nếu cần"""
        # Nếu không có amount nhưng có asset_id, tính tự động
        if 'amount' not in vals and 'asset_id' in vals:
            asset = self.env['asset.asset'].browse(vals['asset_id'])
            if 'rate' not in vals:
                vals['rate'] = asset.category_id.depreciation_rate or 2.0
            
            current_value = asset.current_value
            vals['amount'] = current_value * (vals['rate'] / 100)
            vals['value_before'] = current_value
            vals['value_after'] = current_value - vals['amount']
        
        # Đảm bảo amount không âm
        if 'amount' in vals and vals['amount'] < 0:
            vals['amount'] = 0
        
        return super(AssetDepreciation, self).create(vals)

    def write(self, vals):
        """Override write để cập nhật giá trị tài sản"""
        result = super(AssetDepreciation, self).write(vals)
        
        # Nếu thay đổi amount, cập nhật giá trị tài sản
        if 'amount' in vals:
            for record in self:
                if record.asset_id and record.state == 'posted':
                    record.asset_id._compute_current_value()
        
        return result

    def name_get(self):
        """Hiển thị tên khấu hao"""
        result = []
        for record in self:
            if record.depreciation_date:
                name = f'{record.asset_id.code} - {record.depreciation_date.strftime("%m/%Y")}'
            else:
                name = f'{record.asset_id.code} - Khấu hao'
            result.append((record.id, name))
        return result

    # ========== DEBUG METHODS ==========
    
    def debug_check_cron(self):
        cron = self.env['ir.cron'].search([
            ('model_id.model', '=', 'asset.depreciation'),
            ('code', 'ilike', 'auto_calculate_depreciation')
        ], limit=1)

        if cron:
            message = f"""
    Cron Job: {cron.name}
    Trạng thái: {'Đang hoạt động' if cron.active else 'Tắt'}
    Model: {cron.model_id.model}
    Lần chạy tiếp: {cron.nextcall}
    """
        else:
            message = "Không tìm thấy cron job cho khấu hao"

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Kiểm tra Cron Job',
                'message': message,
                'sticky': True,
            }
        }

    # ========== STATE ACTIONS ==========

    def action_post(self):
        for record in self:
            if record.state != 'draft':
                continue

            # cập nhật trạng thái
            record.state = 'posted'

            # cập nhật lại giá trị tài sản
            if record.asset_id:
                record.asset_id._compute_current_value()


    def action_cancel(self):
        for record in self:
            if record.state == 'cancelled':
                continue

            record.state = 'cancelled'

            # nếu đã ghi nhận thì hoàn lại giá trị tài sản
            if record.asset_id:
                record.asset_id._compute_current_value()


    def action_draft(self):
        for record in self:
            record.state = 'draft'
