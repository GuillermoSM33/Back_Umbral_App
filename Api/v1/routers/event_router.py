from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from db.db import get_db
from db.models.event_model import EventModel
from db.schemas.event_schema import EventOut
from db.schemas.event_schema import EventCreate, EventUpdate
from core.security import get_current_user

router = APIRouter()


@router.get("/", response_model=list[EventOut])
def list_events(limit: int = 20, offset: int = 0, db: Session = Depends(get_db)):
	events = db.query(EventModel).order_by(EventModel.start_date.desc()).offset(offset).limit(limit).all()
	return events


@router.post("/{event_id}/trigger")
def trigger_event(event_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
	event = db.query(EventModel).filter(EventModel.id == event_id).first()
	if not event:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
	event.is_active = not event.is_active
	db.add(event)
	db.commit()
	return {"id": event.id, "is_active": event.is_active}

@router.post("/", response_model=EventOut)
def create_event(payload: EventCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
	if payload.start_date >= payload.end_date:
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="start_date must be before end_date")
	ev = EventModel(title=payload.title, description=payload.description, start_date=payload.start_date, end_date=payload.end_date)
	db.add(ev)
	db.commit()
	db.refresh(ev)
	return ev

@router.delete("/{event_id}")
def delete_event(event_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    ev = db.query(EventModel).filter(EventModel.id == event_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")

    db.delete(ev)
    db.commit()
    return {"detail": "Event deleted"}


@router.patch("/{event_id}", response_model=EventOut)
def update_event(event_id: int, payload: EventUpdate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
	ev = db.query(EventModel).filter(EventModel.id == event_id).first()
	if not ev:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
	for field, val in payload.__dict__.items():
		if val is not None:
			setattr(ev, field, val)
	db.add(ev)
	db.commit()
	db.refresh(ev)
	return ev

@router.get("/count")
def get_events_count(active: bool = None, db: Session = Depends(get_db)):
    query = db.query(EventModel)
    
    if active is not None:
        if active:
            query = query.filter(EventModel.is_active == True)
        else:
            query = query.filter(EventModel.is_active == False)
    
    count = query.count()
    return {"count": count}