from typing import List, Dict, Any, Optional
from datetime import date, datetime, timedelta
from services.base_service import BaseService
from services.medication_record_service import MedicationRecordService
from report.report_generator import ReportGenerator
from database.db_manager import DatabaseManager


class ReportService:
    """报告服务类"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.record_service = MedicationRecordService(db_manager)
        self.report_generator = ReportGenerator(db_manager)
    
    def generate_daily_report(self, target_date: date = None, member_id: int = None) -> Dict[str, Any]:
        """生成日报"""
        return self.report_generator.generate_daily_report(target_date, member_id)
    
    def generate_weekly_report(self, start_date: date = None, member_id: int = None) -> Dict[str, Any]:
        """生成周报"""
        return self.report_generator.generate_weekly_report(start_date, member_id)
    
    def generate_monthly_report(self, year: int = None, month: int = None, 
                                 member_id: int = None) -> Dict[str, Any]:
        """生成月报"""
        return self.report_generator.generate_monthly_report(year, month, member_id)
    
    def export_report_to_text(self, report_data: Dict[str, Any], output_path: str = None) -> str:
        """导出报告为文本格式"""
        return self.report_generator.export_to_text(report_data, output_path)
    
    def get_compliance_trend(self, days: int = 30, member_id: int = None) -> Dict[str, Any]:
        """获取依从趋势"""
        records = self.record_service.get_history(member_id, limit=1000)
        
        # 按天分组
        daily_stats = {}
        for record in records:
            if record.taken_at:
                try:
                    if isinstance(record.taken_at, datetime):
                        record_date = record.taken_at.date()
                    else:
                        record_date = datetime.fromisoformat(str(record.taken_at).replace(' ', 'T')).date()
                    
                    date_key = record_date.isoformat()
                    if date_key not in daily_stats:
                        daily_stats[date_key] = {'total': 0, 'on_time': 0, 'skipped': 0}
                    
                    daily_stats[date_key]['total'] += 1
                    if record.is_skipped:
                        daily_stats[date_key]['skipped'] += 1
                    else:
                        daily_stats[date_key]['on_time'] += 1
                except:
                    continue
        
        # 计算每天的依从率
        trend_data = []
        for date_key in sorted(daily_stats.keys()):
            stats = daily_stats[date_key]
            total = stats['total']
            on_time = stats['on_time']
            compliance_rate = (on_time / total * 100) if total > 0 else 100.0
            
            trend_data.append({
                'date': date_key,
                'total': total,
                'on_time': on_time,
                'skipped': stats['skipped'],
                'compliance_rate': round(compliance_rate, 1)
            })
        
        # 计算总体统计
        if trend_data:
            avg_compliance = sum(d['compliance_rate'] for d in trend_data) / len(trend_data)
            total_doses = sum(d['total'] for d in trend_data)
            total_on_time = sum(d['on_time'] for d in trend_data)
        else:
            avg_compliance = 100.0
            total_doses = 0
            total_on_time = 0
        
        return {
            'trend_data': trend_data,
            'average_compliance': round(avg_compliance, 1),
            'total_doses': total_doses,
            'total_on_time': total_on_time
        }
    
    def get_health_suggestions(self, records: List[Any] = None, 
                                member_id: int = None) -> List[Dict[str, Any]]:
        """获取健康建议"""
        if records is None:
            records = self.record_service.get_history(member_id, limit=500)
        
        suggestions = []
        
        if not records:
            suggestions.append({
                'type': 'info',
                'title': '暂无用药记录',
                'content': '系统中暂无您的用药记录，请确保按时记录用药情况。'
            })
            return suggestions
        
        # 统计漏服情况
        total = len(records)
        skipped = sum(1 for r in records if r.is_skipped)
        late = sum(1 for r in records if r.is_late)
        
        # 漏服过多建议
        if skipped > total * 0.1:
            suggestions.append({
                'type': 'warning',
                'title': '漏服提醒',
                'content': f'您近期漏服了 {skipped} 次药物，占比 {round(skipped/total*100, 1)}%。'
                          f'建议设置更明显的提醒，或请家人协助提醒。'
            })
        
        # 晚服建议
        if late > total * 0.15:
            suggestions.append({
                'type': 'info',
                'title': '服药时间建议',
                'content': f'您有 {late} 次服药时间较晚。建议尽量在规定时间内服药，'
                          f'以保持稳定的血药浓度。'
            })
        
        # 依从率良好
        if skipped == 0 and late == 0:
            suggestions.append({
                'type': 'success',
                'title': '依从性良好',
                'content': '恭喜！您的服药依从性非常好，请继续保持。'
            })
        
        # 复诊提醒（基于用药时长）
        if total >= 30:
            suggestions.append({
                'type': 'info',
                'title': '复诊提醒',
                'content': '您已持续用药一段时间，建议定期复诊，让医生评估治疗效果，'
                          '必要时调整用药方案。'
            })
        
        return suggestions
