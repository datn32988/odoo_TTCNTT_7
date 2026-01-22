# -*- coding: utf-8 -*-
from odoo import models, fields, api, _, tools
from odoo.exceptions import ValidationError

class FinancialDashboard(models.Model):
    _name = 'financial.dashboard'
    _description = 'Dashboard Tài chính Tích hợp'
    _auto = False
    
    # Chỉ số tổng quan
    total_assets_value = fields.Float(string='Tổng giá trị tài sản')
    total_monthly_salary = fields.Float(string='Tổng lương tháng')
    total_monthly_budget = fields.Float(string='Tổng ngân sách tháng')
    budget_utilization = fields.Float(string='Tỷ lệ sử dụng ngân sách (%)')
    
    # Xu hướng
    asset_growth_rate = fields.Float(string='Tăng trưởng tài sản (%)')
    salary_growth_rate = fields.Float(string='Tăng trưởng lương (%)')
    
    # Cảnh báo
    budget_overrun_count = fields.Integer(string='Số ngân sách vượt')
    audit_issues_count = fields.Integer(string='Số vấn đề kiểm toán')
  

    def init(self):
        query = """
                    CREATE OR REPLACE VIEW financial_dashboard AS (
            SELECT
                1::bigint AS id,

                -- Tài sản
                (SELECT COALESCE(SUM(purchase_price), 0.0)
                FROM asset_asset) AS total_assets_value,

                -- Lương tháng
                (SELECT COALESCE(SUM(total_salary), 0.0)
                FROM hr_employee_salary
                WHERE state IN ('confirm', 'paid')) AS total_monthly_salary,

                -- Ngân sách (tổng các phòng ban)
                (SELECT COALESCE(SUM(total_budget), 0.0)
                FROM capital_budget) AS total_monthly_budget,

                -- Tỷ lệ sử dụng ngân sách
                CASE
                    WHEN (SELECT COALESCE(SUM(total_budget), 0.0) FROM capital_budget) > 0
                    THEN
                        (SELECT COALESCE(SUM(total_salary), 0.0)
                        FROM hr_employee_salary
                        WHERE state IN ('confirm', 'paid'))
                        /
                        (SELECT COALESCE(SUM(total_budget), 0.0) FROM capital_budget)
                        * 100
                    ELSE 0.0
                END::double precision AS budget_utilization,

                0.0::double precision AS asset_growth_rate,
                0.0::double precision AS salary_growth_rate,
                0::integer AS budget_overrun_count,
                0::integer AS audit_issues_count
        );


        """
        self.env.cr.execute(query)