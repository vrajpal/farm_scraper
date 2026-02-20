"""
Product data model with all required fields for scraped items.
Uses Pydantic for validation and serialization.
"""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator
import re


class Product(BaseModel):
    """
    Represents a scraped product with all relevant details.
    All fields are validated on creation.
    """
    name: str = Field(..., description="Product name/title")
    sku: str = Field(..., description="Product SKU or unique identifier")
    url: str = Field(..., description="Product detail page URL")
    original_price: Optional[float] = Field(None, description="Original/strikethrough price before sale")
    current_price: float = Field(..., description="Current sale price")
    available_sizes: List[str] = Field(default_factory=list, description="List of available sizes")
    fabric_composition: Optional[str] = Field(None, description="Material/fabric composition details")
    care_instructions: List[str] = Field(default_factory=list, description="Washing/care instructions")
    image_url: Optional[str] = Field(None, description="URL of product image")
    scraped_at: datetime = Field(default_factory=datetime.utcnow, description="Timestamp of scraping")
    source_site: str = Field(..., description="Source website identifier")
    
    @field_validator('original_price', 'current_price', mode='before')
    @classmethod
    def parse_price(cls, v):
        """Convert price strings to float, handling various formats."""
        if v is None or isinstance(v, (int, float)):
            return v
        if isinstance(v, str):
            # Remove currency symbols, spaces, and normalize
            v = re.sub(r'[^\d.,]', '', v)
            # Handle European comma decimal separator
            if ',' in v and '.' in v:
                # Format: 1.234,56 or 1,234.56
                if v.rfind(',') > v.rfind('.'):
                    v = v.replace('.', '').replace(',', '.')
                else:
                    v = v.replace(',', '')
            elif ',' in v:
                # Check if comma is decimal separator
                if len(v.split(',')[-1]) == 2:
                    v = v.replace(',', '.')
                else:
                    v = v.replace(',', '')
            try:
                return float(v) if v else None
            except ValueError:
                return None
        return v
    
    def calculate_discount(self) -> Optional[float]:
        """Calculate discount percentage if original price exists."""
        if self.original_price and self.original_price > 0:
            return round((1 - self.current_price / self.original_price) * 100, 2)
        return None
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization with datetime handling."""
        data = self.model_dump()
        # Handle datetime serialization
        if isinstance(data.get('scraped_at'), datetime):
            data['scraped_at'] = data['scraped_at'].isoformat()
        return data
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
