# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class FinancialReport(models.AbstractModel):
    _name = 'report.financial_management.report_financial_monthly'
    _description = 'Financial Monthly Report'
    
    @api.model
    def _get_report_values(self, docids, data=None):
        docs = self.env['monthly.financial.report'].browse(docids)
        return {
            'doc_ids': docids,
            'doc_model': 'monthly.financial.report',
            'docs': docs,
            'data': data,
        }