# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import datetime, timedelta

from odoo.tools import date

class MonthlyFinancialReport(models.Model):
    _name = 'monthly.financial.report'
    _description = 'Báo cáo tài chính hàng tháng'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'year desc, month desc'
    
    name = fields.Char(
        string='Mã báo cáo',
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
    department_id = fields.Many2one(
        'hr.department',
        string='Phòng ban'
    )
    month = fields.Selection([
        ('1', 'Tháng 1'), ('2', 'Tháng 2'), ('3', 'Tháng 3'),
        ('4', 'Tháng 4'), ('5', 'Tháng 5'), ('6', 'Tháng 6'),
        ('7', 'Tháng 7'), ('8', 'Tháng 8'), ('9', 'Tháng 9'),
        ('10', 'Tháng 10'), ('11', 'Tháng 11'), ('12', 'Tháng 12')
    ], string='Tháng', required=True)
    
    report_date = fields.Date(
        string='Ngày lập báo cáo',
        default=fields.Date.context_today
    )
    
    # Tổng hợp chi phí
    total_asset_cost = fields.Float(
        string='Tổng chi phí tài sản',
        compute='_compute_financial_data'
    )
    
    total_salary_cost = fields.Float(
        string='Tổng chi phí lương',
        compute='_compute_financial_data'
    )
    
    total_depreciation = fields.Float(
        string='Tổng khấu hao',
        compute='_compute_financial_data'
    )
    
    total_disposal_value = fields.Float(
        string='Giá trị thanh lý',
        compute='_compute_financial_data'
    )
    
    total_financial_cost = fields.Float(
        string='Tổng chi phí tài chính',
        compute='_compute_financial_data',
        store=True
    )
    
    # So sánh với ngân sách
    budget_variance = fields.Float(
        string='Chênh lệch ngân sách',
        compute='_compute_budget_comparison'
    )
    
    budget_achievement_rate = fields.Float(
        string='Tỷ lệ đạt ngân sách (%)',
        compute='_compute_budget_comparison'
    )
    
    # Tài sản mới
    new_assets_count = fields.Integer(
        string='Số tài sản mới',
        compute='_compute_asset_statistics'
    )
    
    new_assets_value = fields.Float(
        string='Giá trị tài sản mới',
        compute='_compute_asset_statistics'
    )
    
    # Tài sản thanh lý
    disposed_assets_count = fields.Integer(
        string='Số tài sản thanh lý',
        compute='_compute_asset_statistics'
    )
    
    disposed_assets_value = fields.Float(
        string='Giá trị thanh lý',
        compute='_compute_asset_statistics'
    )
    
    # Thống kê nhân sự
    employee_count = fields.Integer(
        string='Tổng số nhân viên',
        compute='_compute_hr_statistics'
    )
    
    total_salary_paid = fields.Float(
        string='Tổng lương đã trả',
        compute='_compute_hr_statistics'
    )
    
    avg_salary = fields.Float(
        string='Lương trung bình',
        compute='_compute_hr_statistics'
    )
    
    # Chi tiết theo phòng ban
    department_line_ids = fields.One2many(
        'financial.report.department.line',
        'report_id',
        string='Chi tiết theo phòng ban'
    )
    
    # Phân tích
    asset_cost_percentage = fields.Float(
        string='Tỷ trọng chi phí TS (%)',
        compute='_compute_analysis'
    )
    
    salary_cost_percentage = fields.Float(
        string='Tỷ trọng chi phí lương (%)',
        compute='_compute_analysis'
    )
    
    # Kết luận và đề xuất
    conclusion = fields.Text(string='Kết luận')
    recommendations = fields.Text(string='Đề xuất')
    
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('generated', 'Đã tạo'),
        ('reviewed', 'Đã xem xét'),
        ('approved', 'Đã phê duyệt'),
        ('archived', 'Lưu trữ')
    ], string='Trạng thái', default='draft', tracking=True)
    
    @api.depends('year', 'month')
    def _compute_financial_data(self):
        for rec in self:
            # Đặt giá trị mặc định
            rec.total_asset_cost = 0.0
            rec.total_salary_cost = 0.0
            rec.total_depreciation = 0.0
            rec.total_disposal_value = 0.0
            rec.total_financial_cost = 0.0
            
            # Kiểm tra năm và tháng hợp lệ
            if not rec.year or not rec.month:
                continue
            
            # Xử lý tháng an toàn
            try:
                month_int = int(rec.month)
                if month_int < 1 or month_int > 12:
                    continue  # Bỏ qua nếu tháng không hợp lệ
            except (ValueError, TypeError):
                continue  # Bỏ qua nếu không convert được
            
            # Tính ngày đầu tháng và cuối tháng
            try:
                month_start = date(rec.year, month_int, 1)
                if month_int == 12:
                    month_end = date(rec.year + 1, 1, 1) - timedelta(days=1)
                else:
                    month_end = date(rec.year, month_int + 1, 1) - timedelta(days=1)
            except ValueError:
                # Nếu có lỗi về ngày (vd: tháng 13)
                continue
            
            try:
                # Chi phí tài sản
                assets = self.env['asset.asset'].search([
                    ('purchase_date', '>=', month_start),
                    ('purchase_date', '<=', month_end)
                ])
                rec.total_asset_cost = sum(assets.mapped('purchase_price')) if assets else 0.0
            except:
                rec.total_asset_cost = 0.0
            
            try:
                # Chi phí lương
                salaries = self.env['hr.employee.salary'].search([
                    ('salary_month', '=', str(month_int)),  # Dùng string để so sánh
                    ('salary_year', '=', rec.year),
                    ('state', 'in', ['confirm', 'paid'])    
                ])
                rec.total_salary_cost = sum(salaries.mapped('total_salary')) if salaries else 0.0
            except:
                rec.total_salary_cost = 0.0
            
            try:
                # Khấu hao
                depreciations = self.env['asset.depreciation'].search([
                    ('depreciation_date', '>=', month_start),
                    ('depreciation_date', '<=', month_end)
                ])
                rec.total_depreciation = sum(depreciations.mapped('amount')) if depreciations else 0.0
            except:
                rec.total_depreciation = 0.0
            
            try:
                # Thanh lý
                disposals = self.env['asset.asset'].search([
                    ('disposal_date', '>=', month_start),
                    ('disposal_date', '<=', month_end),
                    ('state', '=', 'disposed')
                ])
                rec.total_disposal_value = sum(disposals.mapped('disposal_price')) if disposals else 0.0
            except:
                rec.total_disposal_value = 0.0
            
            # Tổng chi phí
            rec.total_financial_cost = (
                rec.total_asset_cost + 
                rec.total_salary_cost + 
                rec.total_depreciation - 
                rec.total_disposal_value
            )
    
    @api.depends('year', 'month', 'total_financial_cost')
    def _compute_budget_comparison(self):
        for rec in self:
            rec.budget_variance = 0.0
            rec.budget_achievement_rate = 0.0

            if not rec.year or not rec.month:
                continue

            # 1. Tổng ngân sách = tổng ngân sách các phòng ban
            budgets = self.env['capital.budget'].search([
                ('year', '=', rec.year),
                ('month', '=', rec.month),
                ('state', 'in', ['approved', 'done']),  # nếu có trạng thái
            ])

            total_budget = sum(budgets.mapped('total_budget'))

            # 2. So sánh với chi phí thực tế toàn công ty
            rec.budget_variance = total_budget - rec.total_financial_cost

            rec.budget_achievement_rate = (
                (rec.total_financial_cost / total_budget) * 100
                if total_budget else 0.0
            )

    @api.depends('year', 'month')
    
    @api.depends('year', 'month')
    def _compute_asset_statistics(self):
        for rec in self:
            # ===== GUARD CLAUSE – BẮT BUỘC =====
            if not rec.year or not rec.month:
                rec.new_assets_count = 0
                rec.new_assets_value = 0
                rec.disposed_assets_count = 0
                rec.disposed_assets_value = 0
                continue

            try:
                month = int(rec.month)
            except (TypeError, ValueError):
                rec.new_assets_count = 0
                rec.new_assets_value = 0
                rec.disposed_assets_count = 0
                rec.disposed_assets_value = 0
                continue

            if month < 1 or month > 12:
                rec.new_assets_count = 0
                rec.new_assets_value = 0
                rec.disposed_assets_count = 0
                rec.disposed_assets_value = 0
                continue

            # ===== SAFE ZONE =====
            month_start = date(rec.year, month, 1)
            if month == 12:
                month_end = date(rec.year + 1, 1, 1) - timedelta(days=1)
            else:
                month_end = date(rec.year, month + 1, 1) - timedelta(days=1)

            # ===== TÀI SẢN MỚI =====
            new_assets = self.env['asset.asset'].search([
                ('purchase_date', '>=', month_start),
                ('purchase_date', '<=', month_end),
                ('state', 'in', ['active', 'maintenance'])
            ])
            rec.new_assets_count = len(new_assets)
            rec.new_assets_value = sum(new_assets.mapped('purchase_price'))

            # ===== TÀI SẢN THANH LÝ =====
            disposed_assets = self.env['asset.asset'].search([
                ('disposal_date', '>=', month_start),
                ('disposal_date', '<=', month_end),
                ('state', '=', 'disposed')
            ])
            rec.disposed_assets_count = len(disposed_assets)
            rec.disposed_assets_value = sum(disposed_assets.mapped('disposal_price'))
    
    @api.depends('year', 'month')
    def _compute_hr_statistics(self):
        for rec in self:
            # Tổng nhân viên
            employees = self.env['hr.employee'].search([
                ('state', '=', 'working')
            ])
            rec.employee_count = len(employees)
            
            # Tổng lương
            salaries = self.env['hr.employee.salary'].search([
                ('salary_month', '=', rec.month),
                ('salary_year', '=', rec.year),
                ('state', '=', 'paid')
            ])
            rec.total_salary_paid = sum(salaries.mapped('total_salary'))
            rec.avg_salary = rec.total_salary_paid / len(salaries) if salaries else 0
    
    @api.depends('total_asset_cost', 'total_salary_cost', 'total_financial_cost')
    def _compute_analysis(self):
        for rec in self:
            if rec.total_financial_cost:
                rec.asset_cost_percentage = (rec.total_asset_cost / rec.total_financial_cost * 100)
                rec.salary_cost_percentage = (rec.total_salary_cost / rec.total_financial_cost * 100)
            else:
                rec.asset_cost_percentage = 0
                rec.salary_cost_percentage = 0
    
    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code(
                'monthly.financial.report'
            ) or 'FR'
        return super().create(vals)
    
    def action_generate_report(self):
        """Tạo báo cáo tự động"""
        # Tính toán các chỉ số
        self._compute_financial_data()
        self._compute_budget_comparison()
        self._compute_asset_statistics()
        self._compute_hr_statistics()
        self._compute_analysis()
        
        # Tạo chi tiết theo phòng ban
        departments = self.env['hr.department'].search([])
        department_lines = []
        
        for dept in departments:
            # Chi phí tài sản của phòng ban
            assets = self.env['asset.asset'].search([
                ('purchase_date', '>=', date(self.year, int(self.month), 1)),
                ('purchase_date', '<=', date(self.year, int(self.month), 31)),
                ('department_id', '=', dept.id)
            ])
            asset_cost = sum(assets.mapped('purchase_price'))
            
            # Chi phí lương của phòng ban
            salaries = self.env['hr.employee.salary'].search([
                ('salary_month', '=', self.month),
                ('salary_year', '=', self.year),
                ('employee_id.department_id', '=', dept.id),
                ('state', '=', 'paid')
            ])
            salary_cost = sum(salaries.mapped('total_salary'))
            
            if asset_cost > 0 or salary_cost > 0:
                department_lines.append((0, 0, {
                    'department_id': dept.id,
                    'asset_cost': asset_cost,
                    'salary_cost': salary_cost,
                    'total_cost': asset_cost + salary_cost
                }))
        
        self.write({
            'department_line_ids': department_lines,
            'state': 'generated'
        })
        
        return True
    
    def action_export_pdf(self):
        """
        Xuất báo cáo PDF
        """
        raise api.UserError(_('Chức năng xuất PDF chưa được triển khai.'))

    def action_send_email(self):
        """
        Gửi báo cáo qua email
        """
        raise api.UserError(_('Chức năng gửi email chưa được triển khai.'))

class FinancialReportDepartmentLine(models.Model):
    _name = 'financial.report.department.line'
    _description = 'Chi tiết báo cáo tài chính theo phòng ban'
    
    report_id = fields.Many2one('monthly.financial.report', string='Báo cáo')
    department_id = fields.Many2one('hr.department', string='Phòng ban', required=True)
    asset_cost = fields.Float(string='Chi phí tài sản')
    salary_cost = fields.Float(string='Chi phí lương')
    total_cost = fields.Float(string='Tổng chi phí')
    budget = fields.Float(string='Ngân sách')
    variance = fields.Float(string='Chênh lệch', compute='_compute_variance')
    
    @api.depends('total_cost', 'budget')
    def _compute_variance(self):
        for rec in self:
            rec.variance = rec.budget - rec.total_cost