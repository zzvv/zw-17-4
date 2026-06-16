import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from datetime import datetime, timedelta
from app.core.database import get_db
from app.models.models import RepairOrder, Device, MaintenanceRecord
from app.schemas.schemas import RepairOrderOut, RepairOrderCreate, RepairAssign, RepairComplete
from app.routers.auth import get_current_user, require_role

router = APIRouter()

@router.get("", response_model=List[RepairOrderOut])
def list_repairs(status: Optional[str] = None, community_id: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(RepairOrder).options(
        joinedload(RepairOrder.device),
        joinedload(RepairOrder.house),
        joinedload(RepairOrder.assignee)
    ).order_by(RepairOrder.created_at.desc())
    if status: q = q.filter(RepairOrder.status == status)
    if community_id: q = q.filter(RepairOrder.community_id == community_id)
    return q.all()

@router.post("", response_model=RepairOrderOut)
def create_repair(data: RepairOrderCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    order_no = f"BX{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:4]}"
    order = RepairOrder(
        order_no=order_no,
        **data.dict()
    )
    db.add(order)
    if data.device_id:
        device = db.query(Device).filter(Device.id == data.device_id).first()
        if device and device.status != "scrapped":
            device.status = "fault"
    db.commit()
    db.refresh(order)
    return order

@router.post("/{rid}/assign")
def assign_repair(rid: int, data: RepairAssign, db: Session = Depends(get_db), _: RepairOrder = require_role("admin", "manager")):
    order = db.query(RepairOrder).filter(RepairOrder.id == rid).first()
    if not order: raise HTTPException(status_code=404, detail="工单不存在")
    order.assignee_id = data.assignee_id
    order.estimated_cost = data.estimated_cost or 0
    order.status = "assigned"
    db.commit(); return {"message": "派单成功"}

@router.post("/{rid}/start")
def start_repair(rid: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    order = db.query(RepairOrder).filter(RepairOrder.id == rid).first()
    if not order: raise HTTPException(status_code=404, detail="工单不存在")
    order.status = "processing"
    db.commit(); return {"message": "开始处理"}

@router.post("/{rid}/complete")
def complete_repair(rid: int, data: RepairComplete, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    order = db.query(RepairOrder).filter(RepairOrder.id == rid).first()
    if not order: raise HTTPException(status_code=404, detail="工单不存在")
    order.status = "completed"
    order.actual_cost = data.actual_cost
    order.completed_at = datetime.now()
    if data.rating: order.rating = data.rating
    if data.feedback: order.feedback = data.feedback
    if order.device_id:
        device = db.query(Device).filter(Device.id == order.device_id).first()
        if device:
            device.status = "normal"
            device.last_maintenance_date = datetime.now()
            if device.maintenance_cycle_days:
                device.next_maintenance_date = datetime.now() + timedelta(days=device.maintenance_cycle_days)
            record_no = f"WB{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:4]}"
            operator_name = ""
            operator_phone = ""
            if current_user:
                if hasattr(current_user, 'real_name'):
                    operator_name = current_user.real_name or ""
                if hasattr(current_user, 'phone'):
                    operator_phone = current_user.phone or ""
            maintenance = MaintenanceRecord(
                device_id=order.device_id,
                record_no=record_no,
                maintenance_type="repair",
                maintenance_date=datetime.now(),
                operator=operator_name,
                operator_phone=operator_phone,
                content=order.description or "设备故障维修",
                result="已修复",
                cost=data.actual_cost or 0,
                repair_order_id=order.id,
                remark="通过报修工单完成维修"
            )
            db.add(maintenance)
    db.commit(); return {"message": "工单已完成"}

@router.post("/{rid}/close")
def close_repair(rid: int, data: RepairComplete, db: Session = Depends(get_db)):
    order = db.query(RepairOrder).filter(RepairOrder.id == rid).first()
    if not order: raise HTTPException(status_code=404, detail="工单不存在")
    order.status = "closed"
    order.rating = data.rating
    order.feedback = data.feedback
    db.commit(); return {"message": "工单已关闭"}
