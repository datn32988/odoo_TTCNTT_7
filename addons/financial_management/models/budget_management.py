# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import datetime, date
from datetime import timedelta

class CapitalBudget(models.Model):
    _name = 'capital.budget'
    _description = 'Ngân sách vốn'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'year desc, month desc'
    
    name = fields.Char(
        string='Mã ngân sách',
        required=True,
        copy=False,
        readonly=True,
        default='New'
    )
    year = fields.Integer(
        string='Năm',
        required=True,
        default=lambda self: fields.Date.today().year
    )
    month = fields.Selection([
        ('1', 'Tháng 1'), ('2', 'Tháng 2'), ('3', 'Tháng 3'),
        ('4', 'Tháng 4'), ('5', 'Tháng 5'), ('6', 'Tháng 6'),
        ('7', 'Tháng 7'), ('8', 'Tháng 8'), ('9', 'Tháng 9'),
        ('10', 'Tháng 10'), ('11', 'Tháng 11'), ('12', 'Tháng 12')
    ], string='Tháng', required=True)
    
    department_id = fields.Many2one(
        'hr.department',
        string='Phòng ban',
        required=True
    )
    
    # Ngân sách tài sản
    asset_budget = fields.Float(
        string='Ngân sách tài sản',
        required=True,
        tracking=True,
        help='Ngân sách dành cho mua sắm tài sản'
    )
    
    # Ngân sách lương
    salary_budget = fields.Float(
        string='Ngân sách lương',
        required=True,
        tracking=True,
        help='Ngân sách dành cho chi trả lương'
    )
    
    # Ngân sách khác
    other_budget = fields.Float(
        string='Ngân sách khác',
        default=0,
        tracking=True
    )
    
    total_budget = fields.Float(
        string='Tổng ngân sách',
        compute='_compute_total_budget',
        store=True
    )
    
    # Thực tế chi tiêu
    actual_asset_expense = fields.Float(
        string='Chi thực tế tài sản',
        compute='_compute_actual_expenses',
        store=True
    )
    actual_salary_expense = fields.Float(
        string='Chi thực tế lương',
        compute='_compute_actual_expenses',
        store=True
    )
    actual_other_expense = fields.Float(
        string='Chi thực tế khác',
        compute='_compute_actual_expenses',
        store=True
    )
    total_actual_expense = fields.Float(
        string='Tổng chi thực tế',
        compute='_compute_actual_expenses',
        store=True
    )
    
    # Chênh lệch
    asset_variance = fields.Float(
        string='Chênh lệch tài sản',
        compute='_compute_variance',
        store=True
    )
    salary_variance = fields.Float(
        string='Chênh lệch lương',
        compute='_compute_variance',
        store=True
    )
    other_variance = fields.Float(
        string='Chênh lệch khác',
        compute='_compute_variance',
        store=True
    )
    total_variance = fields.Float(
        string='Tổng chênh lệch',
        compute='_compute_variance',
        store=True
    )
    
    # Tỷ lệ sử dụng
    asset_usage_rate = fields.Float(
        string='Tỷ lệ sử dụng TS (%)',
        compute='_compute_usage_rate',
        store=True
    )
    salary_usage_rate = fields.Float(
        string='Tỷ lệ sử dụng lương (%)',
        compute='_compute_usage_rate',
        store=True
    )
    total_usage_rate = fields.Float(
        string='Tỷ lệ sử dụng tổng (%)',
        compute='_compute_usage_rate',
        store=True
    )
    
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('submitted', 'Đã gửi'),
        ('approved', 'Đã duyệt'),
        ('rejected', 'Từ chối'),
        ('closed', 'Đóng')
    ], string='Trạng thái', default='draft', tracking=True)
    
    note = fields.Text(string='Ghi chú')
    
    @api.depends('asset_budget', 'salary_budget', 'other_budget')
    def _compute_total_budget(self):
        for rec in self:
            rec.total_budget = rec.asset_budget + rec.salary_budget + rec.other_budget
    
    @api.depends('asset_budget', 'salary_budget', 'other_budget',
                'actual_asset_expense', 'actual_salary_expense', 'actual_other_expense')
    def _compute_variance(self):
        for rec in self:
            rec.asset_variance = rec.asset_budget - rec.actual_asset_expense
            rec.salary_variance = rec.salary_budget - rec.actual_salary_expense
            rec.other_variance = rec.other_budget - rec.actual_other_expense
            rec.total_variance = rec.total_budget - rec.total_actual_expense
    
    @api.depends('actual_asset_expense', 'asset_budget',
                'actual_salary_expense', 'salary_budget',
                'total_actual_expense', 'total_budget')
    def _compute_usage_rate(self):
        for rec in self:
            rec.asset_usage_rate = (rec.actual_asset_expense / rec.asset_budget * 100) if rec.asset_budget else 0
            rec.salary_usage_rate = (rec.actual_salary_expense / rec.salary_budget * 100) if rec.salary_budget else 0
            rec.total_usage_rate = (rec.total_actual_expense / rec.total_budget * 100) if rec.total_budget else 0
    
    @api.depends('year', 'month', 'department_id')
    def _compute_actual_expenses(self):
        for rec in self:
            # Khởi tạo giá trị mặc định
            rec.actual_asset_expense = 0.0
            rec.actual_salary_expense = 0.0
            rec.total_actual_expense = 0.0
            
            # Kiểm tra năm và tháng hợp lệ
            if not rec.year or not rec.month:
                continue
            
            try:
                # Xử lý month an toàn
                month_int = int(rec.month)
                if month_int < 1 or month_int > 12:
                    month_int = 1
            except (ValueError, TypeError):
                month_int = 1
            
            # Tính ngày đầu tháng và cuối tháng
            try:
                start_date = date(rec.year, month_int, 1)
                # Ngày cuối tháng (xử lý tháng 2, tháng 31 ngày, v.v.)
                if month_int == 12:
                    end_date = date(rec.year, 12, 31)
                else:
                    end_date = date(rec.year, month_int + 1, 1) - timedelta(days=1)
            except ValueError:
                # Nếu ngày không hợp lệ (vd: month=13), dùng tháng 1
                start_date = date(rec.year, 1, 1)
                end_date = date(rec.year, 1, 31)
            
            # Tính chi thực tế cho tài sản
            asset_domain = [
                ('purchase_date', '>=', start_date),
                ('purchase_date', '<=', end_date),
            ]
            if rec.department_id:
                asset_domain.append(('department_id', '=', rec.department_id.id))
            
            assets = self.env['asset.asset'].search(asset_domain)
            rec.actual_asset_expense = sum(assets.mapped('purchase_price')) if assets else 0.0
            
            # Tính chi thực tế cho lương
            salary_domain = []
            if rec.month:
                salary_domain.append(('salary_month', '=', rec.month))
            if rec.year:
                salary_domain.append(('salary_year', '=', rec.year))
            salary_domain.append(('state', '=', 'paid'))
            
            if rec.department_id:
                salary_domain.append(('employee_id.department_id', '=', rec.department_id.id))
            
            salaries = self.env['hr.employee.salary'].search(salary_domain)
            rec.actual_salary_expense = sum(salaries.mapped('total_salary')) if salaries else 0.0
            
            # Tổng chi thực tế
            rec.total_actual_expense = rec.actual_asset_expense + rec.actual_salary_expense + rec.actual_other_expense
    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code(
                'capital.budget'
            ) or 'BUD'
        return super().create(vals)
    
    @api.constrains('year', 'month', 'department_id')
    def _check_unique_budget(self):
        for rec in self:
            existing = self.search([
                ('year', '=', rec.year),
                ('month', '=', rec.month),
                ('department_id', '=', rec.department_id.id),
                ('id', '!=', rec.id)
            ])
            if existing:
                raise ValidationError(_('Đã tồn tại ngân sách cho phòng ban này trong tháng/năm này!'))
            
    def action_reopen(self):
        for rec in self:
            rec.state = 'draft'

    def action_submit(self):
        for rec in self:
            rec.state = 'submitted'

    def action_approve(self):
        for rec in self:
            rec.state = 'approved'

    def action_reject(self):
        for rec in self:
            rec.state = 'rejected'

    def action_close(self):
        for rec in self:
            rec.state = 'closed'

    def action_view_report(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Báo cáo ngân sách',
            'res_model': 'capital.budget.report',
            'view_mode': 'tree,form',
            'domain': [('budget_id', '=', self.id)],
            'context': {
                'default_budget_id': self.id,
            },
        }
    budget_achievement_rate = fields.Float(
        string='Tỷ lệ đạt ngân sách (%)',
        compute='_compute_budget_achievement_rate',
        store=True
    )

    @api.depends('planned_amount', 'actual_amount')
    def _compute_budget_achievement_rate(self):
        for rec in self:
            if rec.planned_amount:
                rec.budget_achievement_rate = (rec.actual_amount / rec.planned_amount) * 100
            else:
                rec.budget_achievement_rate = 0.0


    planned_amount = fields.Monetary(
        string='Ngân sách kế hoạch',
        required=True
    )

    actual_amount = fields.Monetary(
        string='Thực chi',
        compute='_compute_actual_amount',
        store=True
    )

    currency_id = fields.Many2one(
        'res.currency',
        string='Tiền tệ',
        default=lambda self: self.env.company.currency_id,
        required=True
    )
    report_date = fields.Date(
        string='Ngày báo cáo',
        default=fields.Date.context_today
    )