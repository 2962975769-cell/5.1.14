from typing import List, Optional, Dict, Any
from services.base_service import BaseService
from models.member_model import FamilyMember
from database.db_manager import DatabaseManager


class MemberService(BaseService[FamilyMember]):
    """家庭成员服务类"""
    
    def __init__(self, db_manager: DatabaseManager):
        super().__init__(db_manager)
    
    def _to_model(self, data: Dict[str, Any]) -> FamilyMember:
        """将数据库数据转换为模型对象"""
        return FamilyMember.from_dict(data)
    
    def _to_dict(self, model: FamilyMember) -> Dict[str, Any]:
        """将模型对象转换为数据库字典"""
        return model.to_dict()
    
    def get_all(self) -> List[FamilyMember]:
        """获取所有家庭成员"""
        raw_data = self.db_manager.get_all_members()
        return [self._to_model(item) for item in raw_data]
    
    def get_by_id(self, member_id: int) -> Optional[FamilyMember]:
        """根据ID获取家庭成员"""
        raw_data = self.db_manager.get_member(member_id)
        if raw_data:
            return self._to_model(raw_data)
        return None
    
    def create(self, member: FamilyMember) -> int:
        """创建新家庭成员"""
        data = self._to_dict(member)
        return self.db_manager.add_member(data)
    
    def create_from_dict(self, data: Dict[str, Any]) -> int:
        """从字典创建家庭成员"""
        return self.db_manager.add_member(data)
    
    def update(self, member: FamilyMember) -> bool:
        """更新家庭成员"""
        if not member.id:
            return False
        data = self._to_dict(member)
        return self.db_manager.update_member(member.id, data)
    
    def update_by_dict(self, member_id: int, data: Dict[str, Any]) -> bool:
        """使用字典更新家庭成员"""
        return self.db_manager.update_member(member_id, data)
    
    def delete(self, member_id: int) -> bool:
        """删除家庭成员"""
        return self.db_manager.delete_member(member_id)
    
    def get_member_count(self) -> int:
        """获取家庭成员数量"""
        members = self.get_all()
        return len(members)
    
    def get_members_for_combobox(self) -> List[tuple]:
        """获取用于下拉框的成员列表"""
        members = self.get_all()
        return [(m.id, m.name) for m in members]
