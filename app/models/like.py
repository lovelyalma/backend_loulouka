from sqlalchemy import Column, Integer, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class Like(Base):
    __tablename__ = "likes"

    id = Column(Integer, primary_key=True, index=True)

    # Qui a liké
    liker_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    # Qui a été liké
    liked_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    # Si les deux se sont likés mutuellement → c'est un match !
    is_match = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relations
    liker = relationship("User", foreign_keys=[liker_id], backref="likes_given")
    liked = relationship("User", foreign_keys=[liked_id], backref="likes_received")