# -*- coding: utf-8 -*-
from odoo import models, fields, api

class AssetCategory(models.Model):
    _name = 'asset.category'
    _description = 'Loại tài sản'
    _order = 'name'

    name = fields.Char(string='Tên loại tài sản', required=True)
    code = fields.Char(string='Mã loại', required=True)
    description = fields.Text(string='Mô tả')
    depreciation_rate = fields.Float(
        string='Tỷ lệ khấu hao (%/tháng)',
        default=2.0,
        help='Tỷ lệ khấu hao hàng tháng theo phần trăm'
    )
    asset_count = fields.Integer(
        string='Số lượng tài sản',
        compute='_compute_asset_count'
    )
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'Mã loại tài sản phải là duy nhất!')
    ]

    @api.depends('asset_ids')
    def _compute_asset_count(self):
        for record in self:
            record.asset_count = len(record.asset_ids)

    asset_ids = fields.One2many('asset.asset', 'category_id', string='Tài sản')

    def action_view_assets(self):
        """Xem danh sách tài sản thuộc loại này"""
        self.ensure_one()
        return {
            'name': f'Tài sản - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'asset.asset',
            'view_mode': 'tree,form',
            'domain': [('category_id', '=', self.id)],
            'context': {'default_category_id': self.id}
        }