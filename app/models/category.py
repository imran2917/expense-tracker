from core.db import BASE
from sqlalchemy import Column, Integer, String, ForeignKey, Boolean
from sqlalchemy.orm import relationship


class Category(BASE):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    is_default = Column(Boolean, nullable= False, default=  False)

    user = relationship("User", back_populates="categories")
    expenses = relationship("Expense", back_populates="category")