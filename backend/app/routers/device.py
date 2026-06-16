import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
from app.core.database import get_db
from app.models.models import Device, MaintenanceRecord, RepairOrder
from app.schemas.schemas import DeviceOut, DeviceCreate, DeviceUpdate, MaintenanceRecordOut, MaintenanceRecordCreate
from app.routers.auth import get_current_user

router = APIRouter()

def generate_device_no():
    return f"SB{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:4]}"

def generate_record_no():
    return f"WB{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:4]}"

def calc_next_maintenance(last_date: Optional[datetime], cycle_days: int):
    if last_date:
        return last_date + timedelta(days=cycle_days)
    return None

@router.get("", response_model=List[DeviceOut])
def list_devices(
    category: Optional[str] = None,
    status: Optional[str] = None,
    community_id: Optional[int] = None,
    expiring_days: Optional[int] = None,
    db: Session = Depends(get_db)
):
    q = db.query(Device).order_by(Device.created_at.desc())
    if category:
        q = q.filter(Device.category == category)
    if status:
        q = q.filter(Device.status == status)
    if community_id:
        q = q.filter(Device.community_id == community_id)
    if expiring_days is not None:
        threshold = datetime.now() + timedelta(days=expiring_days)
        q = q.filter(Device.next_maintenance_date <= threshold)
    return q.all()

@router.get("/stats/summary")
def device_stats(db: Session = Depends(get_db)):
    total = db.query(Device).count()
    categories = {}
    for cat in ["elevator", "fire", "access", "monitoring", "power", "water", "other"]:
        categories[cat] = db.query(Device).filter(Device.category == cat).count()
    statuses = {}
    for st in ["normal", "warning", "fault", "maintenance", "scrapped"]:
        statuses[st] = db.query(Device).filter(Device.status == st).count()
    threshold = datetime.now() + timedelta(days=30)
    expiring = db.query(Device).filter(
        Device.next_maintenance_date <= threshold,
        Device.status != "scrapped"
    ).count()
    return {
        "total": total,
        "by_category": categories,
        "by_status": statuses,
        "expiring_in_30_days": expiring
    }

@router.get("/{did}", response_model=DeviceOut)
def get_device(did: int, db: Session = Depends(get_db)):
    device = db.query(Device).filter(Device.id == did).first()
    if not device:
        raise HTTPException(status_code=404, detail="设备不存在")
    return device

@router.get("/{did}/detail")
def get_device_detail(did: int, db: Session = Depends(get_db)):
    device = db.query(Device).filter(Device.id == did).first()
    if not device:
        raise HTTPException(status_code=404, detail="设备不存在")
    maintenance_records = db.query(MaintenanceRecord).filter(
        MaintenanceRecord.device_id == did
    ).order_by(MaintenanceRecord.maintenance_date.desc()).all()
    repair_orders = db.query(RepairOrder).filter(
        RepairOrder.device_id == did
    ).order_by(RepairOrder.created_at.desc()).all()
    return {
        "device": DeviceOut.model_validate(device).model_dump(),
        "maintenance_records": [MaintenanceRecordOut.model_validate(r).model_dump() for r in maintenance_records],
        "repair_orders": [
            {
                "id": ro.id,
                "order_no": ro.order_no,
                "category": ro.category,
                "description": ro.description,
                "status": ro.status,
                "created_at": ro.created_at.isoformat() if ro.created_at else None,
            }
            for ro in repair_orders
        ]
    }

@router.post("", response_model=DeviceOut)
def create_device(data: DeviceCreate, db: Session = Depends(get_db), _=Depends(get_current_user)):
    device_data = data.dict()
    device_data["device_no"] = generate_device_no()
    if device_data.get("last_maintenance_date") and device_data.get("maintenance_cycle_days"):
        device_data["next_maintenance_date"] = calc_next_maintenance(
            device_data["last_maintenance_date"],
            device_data["maintenance_cycle_days"]
        )
    device = Device(**device_data)
    db.add(device)
    db.commit()
    db.refresh(device)
    return device

@router.put("/{did}", response_model=DeviceOut)
def update_device(did: int, data: DeviceUpdate, db: Session = Depends(get_db), _=Depends(get_current_user)):
    device = db.query(Device).filter(Device.id == did).first()
    if not device:
        raise HTTPException(status_code=404, detail="设备不存在")
    update_data = data.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(device, key, value)
    if "last_maintenance_date" in update_data or "maintenance_cycle_days" in update_data:
        device.next_maintenance_date = calc_next_maintenance(
            device.last_maintenance_date,
            device.maintenance_cycle_days
        )
    db.commit()
    db.refresh(device)
    return device

@router.delete("/{did}")
def delete_device(did: int, db: Session = Depends(get_db), _=Depends(get_current_user)):
    device = db.query(Device).filter(Device.id == did).first()
    if not device:
        raise HTTPException(status_code=404, detail="设备不存在")
    if device.repair_orders:
        raise HTTPException(status_code=400, detail="该设备存在关联工单，无法删除")
    db.delete(device)
    db.commit()
    return {"message": "删除成功"}

@router.get("/{did}/maintenance", response_model=List[MaintenanceRecordOut])
def list_maintenance(did: int, db: Session = Depends(get_db)):
    device = db.query(Device).filter(Device.id == did).first()
    if not device:
        raise HTTPException(status_code=404, detail="设备不存在")
    return db.query(MaintenanceRecord).filter(
        MaintenanceRecord.device_id == did
    ).order_by(MaintenanceRecord.maintenance_date.desc()).all()

@router.post("/{did}/maintenance", response_model=MaintenanceRecordOut)
def create_maintenance(
    did: int,
    data: MaintenanceRecordCreate,
    db: Session = Depends(get_db),
    _=Depends(get_current_user)
):
    device = db.query(Device).filter(Device.id == did).first()
    if not device:
        raise HTTPException(status_code=404, detail="设备不存在")
    record_data = data.dict()
    record_data["device_id"] = did
    record_data["record_no"] = generate_record_no()
    record = MaintenanceRecord(**record_data)
    db.add(record)
    device.last_maintenance_date = data.maintenance_date
    device.next_maintenance_date = calc_next_maintenance(
        data.maintenance_date,
        device.maintenance_cycle_days
    )
    if data.maintenance_type in ["repair", "overhaul"]:
        device.status = "normal"
    elif data.maintenance_type == "inspection":
        if device.status == "maintenance":
            device.status = "normal"
    db.commit()
    db.refresh(record)
    return record

@router.post("/{did}/to-repair")
def device_to_repair(did: int, db: Session = Depends(get_db), _=Depends(get_current_user)):
    device = db.query(Device).filter(Device.id == did).first()
    if not device:
        raise HTTPException(status_code=404, detail="设备不存在")
    device.status = "fault"
    db.commit()
    return {"message": "设备状态已更新为故障", "device_id": did}
