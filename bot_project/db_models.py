from sqlalchemy import Column, Integer, String, Float, DateTime, BigInteger, Boolean
from sqlalchemy.orm import declarative_base
from datetime import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    
    user_id = Column(BigInteger, primary_key=True)
    balance_available = Column(Float, default=0.0)
    balance_pending = Column(Float, default=0.0)
    ref_balance_available = Column(Float, default=0.0)
    ref_balance_pending = Column(Float, default=0.0) 
    vodafone_number = Column(String, nullable=True)
    banned = Column(Boolean, default=False)
    has_active_session = Column(Boolean, default=False)
    today_success = Column(Integer, default=0)
    today_failed = Column(Integer, default=0)

class Log(Base):
    __tablename__ = 'logs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger)
    status = Column(String)
    type = Column(String)
    timestamp = Column(DateTime, default=datetime.now)

class Referral(Base):
    __tablename__ = 'referrals'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    referrer_id = Column(BigInteger, nullable=False)
    referred_id = Column(BigInteger, nullable=False)
    timestamp = Column(DateTime, default=datetime.now)

# هذا هو الجدول الجديد الذي يحل مشكلة الـ APK
class Setting(Base):
    __tablename__ = 'settings'
    
    key = Column(String, primary_key=True)
    value = Column(String)