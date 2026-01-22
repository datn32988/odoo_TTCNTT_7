# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request
import json
from datetime import datetime, timedelta

class FinancialDashboardController(http.Controller):
    
    @http.route('/financial_dashboard/data', type='json', auth='user')
    def get_dashboard_data(self, **kwargs):
        """Lấy dữ liệu cho dashboard"""
        user = request.env.user
        current_date = datetime.now()
        
        # Tính toán các chỉ số
        # Tổng giá trị tài sản
        assets = request.env['asset.asset'].search([
            ('state', 'in', ['active', 'maintenance'])
        ])
        total_assets_value = sum(assets.mapped('current_value') or [0])
        
        # Tổng lương tháng này
        current_month = str(current_date.month)
        current_year = current_date.year
        salaries = request.env['hr.employee.salary'].search([
            ('salary_month', '=', current_month),
            ('salary_year', '=', current_year),
            ('state', '=', 'paid')
        ])
        total_monthly_salary = sum(salaries.mapped('total_salary') or [0])
        
        # Tổng ngân sách tháng này
        budgets = request.env['capital.budget'].search([
            ('year', '=', current_year),
            ('month', '=', current_month),
            ('state', '=', 'approved')
        ])
        total_monthly_budget = sum(budgets.mapped('total_budget') or [0])
        
        # Tỷ lệ sử dụng ngân sách
        budget_utilization = 0
        if total_monthly_budget > 0:
            budget_utilization = (total_assets_value + total_monthly_salary) / total_monthly_budget * 100
        
        # Số ngân sách vượt
        budget_overrun = request.env['capital.budget'].search_count([
            ('total_variance', '<', 0),
            ('state', '=', 'approved')
        ])
        
        # Số vấn đề kiểm toán
        audit_issues = request.env['asset.audit'].search_count([
            ('missing_assets', '>', 0),
            ('state', '=', 'completed')
        ])
        
        # Dữ liệu cho biểu đồ
        chart_data = self._get_chart_data()
        
        return {
            'total_assets_value': total_assets_value,
            'total_monthly_salary': total_monthly_salary,
            'total_monthly_budget': total_monthly_budget,
            'budget_utilization': budget_utilization,
            'budget_overrun_count': budget_overrun,
            'audit_issues_count': audit_issues,
            'chart_data': chart_data,
        }
    
    def _get_chart_data(self):
        """Lấy dữ liệu cho biểu đồ"""
        # Dữ liệu phân bổ chi phí theo phòng ban
        departments = request.env['hr.department'].search([])
        department_data = []
        
        for dept in departments:
            # Chi phí tài sản
            assets = request.env['asset.asset'].search([
                ('department_id', '=', dept.id),
                ('state', 'in', ['active', 'maintenance'])
            ])
            asset_cost = sum(assets.mapped('current_value') or [0])
            
            # Chi phí lương tháng này
            current_month = str(datetime.now().month)
            current_year = datetime.now().year
            salaries = request.env['hr.employee.salary'].search([
                ('salary_month', '=', current_month),
                ('salary_year', '=', current_year),
                ('employee_id.department_id', '=', dept.id),
                ('state', '=', 'paid')
            ])
            salary_cost = sum(salaries.mapped('total_salary') or [0])
            
            if asset_cost > 0 or salary_cost > 0:
                department_data.append({
                    'name': dept.name,
                    'asset_cost': asset_cost,
                    'salary_cost': salary_cost,
                    'total_cost': asset_cost + salary_cost
                })
        
        # Dữ liệu xu hướng 6 tháng
        trend_data = self._get_trend_data(6)
        
        return {
            'department_distribution': department_data,
            'trend_data': trend_data
        }
    
    def _get_trend_data(self, months=6):
        """Lấy dữ liệu xu hướng cho n tháng gần nhất"""
        current_date = datetime.now()
        trend_data = []
        
        for i in range(months-1, -1, -1):
            target_date = current_date - timedelta(days=30*i)
            month = str(target_date.month)
            year = target_date.year
            
            # Chi phí tài sản tháng đó
            month_start = datetime(year, target_date.month, 1)
            if target_date.month == 12:
                month_end = datetime(year + 1, 1, 1) - timedelta(days=1)
            else:
                month_end = datetime(year, target_date.month + 1, 1) - timedelta(days=1)
            
            assets = request.env['asset.asset'].search([
                ('purchase_date', '>=', month_start),
                ('purchase_date', '<=', month_end)
            ])
            asset_cost = sum(assets.mapped('purchase_price') or [0])
            
            # Chi phí lương tháng đó
            salaries = request.env['hr.employee.salary'].search([
                ('salary_month', '=', month),
                ('salary_year', '=', year),
                ('state', '=', 'paid')
            ])
            salary_cost = sum(salaries.mapped('total_salary') or [0])
            
            trend_data.append({
                'month': f"{month}/{year}",
                'asset_cost': asset_cost,
                'salary_cost': salary_cost,
                'total_cost': asset_cost + salary_cost
            })
        
        return trend_data