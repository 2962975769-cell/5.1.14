import os
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional, Any
from collections import defaultdict
from pathlib import Path

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False


class ReportGenerator:
    """用药报告生成器"""
    
    def __init__(self, db_manager):
        """初始化报告生成器"""
        self.db_manager = db_manager
    
    def generate_daily_report(self, target_date: date = None, member_id: int = None) -> Dict:
        """生成日报
        
        Args:
            target_date: 目标日期，默认为今天
            member_id: 成员ID，None表示所有成员
        
        Returns:
            包含报告数据的字典
        """
        if target_date is None:
            target_date = date.today()
        
        # 获取用药记录
        records = self.db_manager.get_medication_history(member_id=member_id, limit=1000)
        
        # 筛选目标日期的记录
        date_str = target_date.isoformat()
        daily_records = []
        for record in records:
            taken_at = record.get('taken_at', '')
            if date_str in str(taken_at):
                daily_records.append(record)
        
        # 统计
        total_doses = len(daily_records)
        skipped = sum(1 for r in daily_records if r.get('is_skipped'))
        late = sum(1 for r in daily_records if r.get('is_late'))
        on_time = total_doses - skipped - late
        
        # 按成员统计
        member_stats = defaultdict(lambda: {'total': 0, 'skipped': 0, 'late': 0, 'on_time': 0})
        for record in daily_records:
            member_name = record.get('member_name', '未知')
            member_stats[member_name]['total'] += 1
            if record.get('is_skipped'):
                member_stats[member_name]['skipped'] += 1
            elif record.get('is_late'):
                member_stats[member_name]['late'] += 1
            else:
                member_stats[member_name]['on_time'] += 1
        
        # 按药品统计
        medicine_stats = defaultdict(lambda: {'total': 0, 'members': set()})
        for record in daily_records:
            med_name = record.get('medicine_name', '未知')
            medicine_stats[med_name]['total'] += 1
            medicine_stats[med_name]['members'].add(record.get('member_name', '未知'))
        
        # 计算依从率
        compliance_rate = (on_time / total_doses * 100) if total_doses > 0 else 100.0
        
        return {
            'report_type': 'daily',
            'date': target_date.isoformat(),
            'summary': {
                'total_doses': total_doses,
                'on_time': on_time,
                'late': late,
                'skipped': skipped,
                'compliance_rate': round(compliance_rate, 1)
            },
            'member_stats': dict(member_stats),
            'medicine_stats': {k: {'total': v['total'], 'members': list(v['members'])} 
                              for k, v in medicine_stats.items()},
            'records': daily_records
        }
    
    def generate_weekly_report(self, start_date: date = None, member_id: int = None) -> Dict:
        """生成周报
        
        Args:
            start_date: 开始日期，默认为本周一
            member_id: 成员ID
        """
        if start_date is None:
            today = date.today()
            start_date = today - timedelta(days=today.weekday())
        
        end_date = start_date + timedelta(days=6)
        
        # 获取记录
        records = self.db_manager.get_medication_history(member_id=member_id, limit=1000)
        
        # 筛选日期范围内的记录
        week_records = []
        for record in records:
            taken_at = record.get('taken_at', '')
            # 简单的日期匹配，实际应该解析日期
            record_date = self._parse_record_date(taken_at)
            if record_date and start_date <= record_date <= end_date:
                week_records.append(record)
        
        # 按天统计
        daily_data = []
        for i in range(7):
            day_date = start_date + timedelta(days=i)
            day_str = day_date.isoformat()
            day_records = []
            for record in week_records:
                record_date = self._parse_record_date(record.get('taken_at', ''))
                if record_date and record_date == day_date:
                    day_records.append(record)
            
            total = len(day_records)
            skipped = sum(1 for r in day_records if r.get('is_skipped'))
            late = sum(1 for r in day_records if r.get('is_late'))
            on_time = total - skipped - late
            
            daily_data.append({
                'date': day_date.isoformat(),
                'weekday': ['周一', '周二', '周三', '周四', '周五', '周六', '周日'][i],
                'total': total,
                'on_time': on_time,
                'late': late,
                'skipped': skipped,
                'compliance_rate': round((on_time / total * 100) if total > 0 else 100.0, 1)
            })
        
        # 总体统计
        total_week = len(week_records)
        skipped_week = sum(1 for r in week_records if r.get('is_skipped'))
        late_week = sum(1 for r in week_records if r.get('is_late'))
        on_time_week = total_week - skipped_week - late_week
        
        return {
            'report_type': 'weekly',
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'summary': {
                'total_doses': total_week,
                'on_time': on_time_week,
                'late': late_week,
                'skipped': skipped_week,
                'compliance_rate': round((on_time_week / total_week * 100) if total_week > 0 else 100.0, 1)
            },
            'daily_data': daily_data,
            'records': week_records
        }
    
    def generate_monthly_report(self, year: int = None, month: int = None, member_id: int = None) -> Dict:
        """生成月报"""
        if year is None:
            year = date.today().year
        if month is None:
            month = date.today().month
        
        # 获取记录
        records = self.db_manager.get_medication_history(member_id=member_id, limit=2000)
        
        # 筛选该月的记录
        month_records = []
        for record in records:
            record_date = self._parse_record_date(record.get('taken_at', ''))
            if record_date and record_date.year == year and record_date.month == month:
                month_records.append(record)
        
        # 统计
        total = len(month_records)
        skipped = sum(1 for r in month_records if r.get('is_skipped'))
        late = sum(1 for r in month_records if r.get('is_late'))
        on_time = total - skipped - late
        
        # 生成建议
        suggestions = self._generate_suggestions(month_records, member_id)
        
        return {
            'report_type': 'monthly',
            'year': year,
            'month': month,
            'summary': {
                'total_doses': total,
                'on_time': on_time,
                'late': late,
                'skipped': skipped,
                'compliance_rate': round((on_time / total * 100) if total > 0 else 100.0, 1)
            },
            'suggestions': suggestions,
            'records': month_records
        }
    
    def _parse_record_date(self, taken_at: str) -> Optional[date]:
        """解析记录中的日期"""
        if not taken_at:
            return None
        
        try:
            # 尝试多种格式解析
            for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d']:
                try:
                    dt = datetime.strptime(str(taken_at)[:19], fmt)
                    return dt.date()
                except:
                    continue
            
            # 简单的ISO格式解析
            if ' ' in taken_at:
                date_part = taken_at.split(' ')[0]
            else:
                date_part = taken_at[:10]
            
            parts = date_part.split('-')
            if len(parts) >= 3:
                return date(int(parts[0]), int(parts[1]), int(parts[2]))
        except:
            pass
        
        return None
    
    def _generate_suggestions(self, records: List[Dict], member_id: int = None) -> List[Dict]:
        """根据用药历史生成建议"""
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
        skipped = sum(1 for r in records if r.get('is_skipped'))
        late = sum(1 for r in records if r.get('is_late'))
        
        # 漏服过多建议
        if skipped > total * 0.1:  # 漏服超过10%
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
        # 检查是否有长期用药
        if total >= 30:  # 用药超过30次
            suggestions.append({
                'type': 'info',
                'title': '复诊提醒',
                'content': '您已持续用药一段时间，建议定期复诊，让医生评估治疗效果，'
                          '必要时调整用药方案。'
            })
        
        return suggestions
    
    def export_to_text(self, report_data: Dict, output_path: str = None) -> str:
        """导出报告为文本格式"""
        lines = []
        
        # 标题
        if report_data['report_type'] == 'daily':
            lines.append("=" * 60)
            lines.append(f"                      用药日报 - {report_data['date']}")
            lines.append("=" * 60)
        elif report_data['report_type'] == 'weekly':
            lines.append("=" * 60)
            lines.append(f"                      用药周报")
            lines.append(f"                 {report_data['start_date']} 至 {report_data['end_date']}")
            lines.append("=" * 60)
        elif report_data['report_type'] == 'monthly':
            lines.append("=" * 60)
            lines.append(f"                      用药月报 - {report_data['year']}年{report_data['month']}月")
            lines.append("=" * 60)
        
        lines.append("")
        
        # 统计摘要
        summary = report_data['summary']
        lines.append("【统计摘要】")
        lines.append(f"  总服药次数: {summary['total_doses']}")
        lines.append(f"  按时服药: {summary['on_time']}")
        lines.append(f"  延迟服药: {summary['late']}")
        lines.append(f"  漏服: {summary['skipped']}")
        lines.append(f"  依从率: {summary['compliance_rate']}%")
        lines.append("")
        
        # 周报的每日数据
        if report_data['report_type'] == 'weekly' and 'daily_data' in report_data:
            lines.append("【每日数据】")
            for day_data in report_data['daily_data']:
                lines.append(f"  {day_data['weekday']} ({day_data['date']}):")
                lines.append(f"    总次数: {day_data['total']}, 按时: {day_data['on_time']}, "
                           f"延迟: {day_data['late']}, 漏服: {day_data['skipped']}")
                lines.append(f"    当日依从率: {day_data['compliance_rate']}%")
            lines.append("")
        
        # 建议
        if 'suggestions' in report_data and report_data['suggestions']:
            lines.append("【健康建议】")
            for sug in report_data['suggestions']:
                type_icon = {'warning': '⚠️', 'success': '✅', 'info': 'ℹ️'}.get(sug['type'], '•')
                lines.append(f"  {type_icon} {sug['title']}")
                lines.append(f"     {sug['content']}")
            lines.append("")
        
        # 记录列表
        if 'records' in report_data and report_data['records']:
            lines.append("【用药记录明细】")
            lines.append("-" * 60)
            for rec in report_data['records']:
                status = []
                if rec.get('is_skipped'):
                    status.append("漏服")
                if rec.get('is_late'):
                    status.append("晚服")
                status_str = f"({', '.join(status)})" if status else ""
                
                lines.append(f"  时间: {rec.get('taken_at', '未知')}")
                lines.append(f"  成员: {rec.get('member_name', '未知')}")
                lines.append(f"  药品: {rec.get('medicine_name', '未知')}")
                lines.append(f"  剂量: {rec.get('dosage_taken', '-')} {rec.get('dosage_unit', '')} {status_str}")
                if rec.get('notes'):
                    lines.append(f"  备注: {rec['notes']}")
                lines.append("")
        
        lines.append("=" * 60)
        lines.append(f"报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        text = '\n'.join(lines)
        
        # 保存到文件
        if output_path:
            try:
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(text)
            except Exception as e:
                print(f"保存报告失败: {e}")
        
        return text
    
    def export_to_csv(self, report_data: Dict, output_path: str) -> bool:
        """导出报告为CSV格式（需要pandas）"""
        if not PANDAS_AVAILABLE:
            print("pandas未安装，无法导出CSV")
            return False
        
        try:
            records = report_data.get('records', [])
            if not records:
                return False
            
            df = pd.DataFrame(records)
            df.to_csv(output_path, index=False, encoding='utf-8-sig')
            return True
        except Exception as e:
            print(f"导出CSV失败: {e}")
            return False
