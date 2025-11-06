from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

# 설문조사 관련 모델 # 기본값: None
class SurveyAnswers(BaseModel):
    """설문조사 응답 데이터"""
    pregnancy_status: Optional[str] = None # 임신/수유 상태
    smoking_status: Optional[str] = None # 흡연 여부
    has_comorbidity: Optional[bool] = None # 기저질환 유무
    comorbidities: Optional[List[str]] = [] # 기저질환 목록
    comorbidities_by_category: Optional[Dict[str, List[str]]] = {}
    on_medication: Optional[bool] = None # 복용 약물 유무
    medications: Optional[List[str]] = [] # 복용 약물 목록
    medications_by_category: Optional[Dict[str, List[str]]] = {}
    exercise_freq: Optional[str] = None # 운동 빈도
    exercise_intensity: Optional[str] = None # 운동 강도
    exercise_types: Optional[List[str]] = [] # 운동 종류

class OnboardingSurvey(BaseModel):
    """온보딩 설문조사 전체 데이터"""
    type: str = Field(default="onboarding_survey") # Field: 필드 추가 설정
    submitted_at: str # ISO 8601(날짜&시간 표현 국제 표준 방식) 형식
    answers: SurveyAnswers
    user_id: Optional[str] = None # 추후 연결용

class MetaInfo(BaseModel):
    """사용자 기본 정보"""
    age: Optional[int] = None
    gender: Optional[str] = None
    height: Optional[float] = None
    weight: Optional[float] = None

class SignalData(BaseModel):
    """호흡 압력 시계열 데이터"""
    sampling_rate: int # Hz 단위
    raw_data: List[float] # 압력 시계열 (Combined 값들)
    adc0_values: Optional[List[int]] = None # ADC0 원본 (선택사항)
    adc1_values: Optional[List[int]] = None # ADC1 원본 (선택사항)
    times: Optional[List[float]] = None # 시간 배열 (초 단위)

class AnalysisResult(BaseModel):
    """분석 결과"""
    duration_ms: float 
    strength: str # "High" or "Low"
    patch_count: int
    max_pressure: Optional[float] = None
    min_pressure: Optional[float] = None
    mean_pressure: Optional[float] = None

class SessionUpload(BaseModel):
    """호흡 세션 업로드 데이터"""
    user_id: str
    meta_info: Optional[MetaInfo] = None
    signal: SignalData
    session_name: Optional[str] = None # 세션 이름 (예: "MAX", "NORMAL")

# 통합 응답 모델
class UserProfile(BaseModel):
    """사용자 프로필 (설문 + 기본정보)"""
    user_id: str
    survey: Optional[SurveyAnswers] = None
    meta_info: Optional[MetaInfo] = None
    created_at: datetime
    updated_at: datetime