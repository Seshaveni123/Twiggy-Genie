from pydantic import BaseModel, ConfigDict, Field


class RestaurantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    city: str
    cuisine: str
    description: str
    lat: float
    lng: float
    rating: float
    open_hours: str
    is_open: bool
    price_band: int


class DishResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    restaurant_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: int
    prep_minutes: int
    rating: float


class PaginatedRestaurantsResponse(BaseModel):
    total: int = Field(..., description="Total matching restaurants")
    limit: int
    offset: int
    items: list[RestaurantResponse]


class PaginatedDishesResponse(BaseModel):
    total: int = Field(..., description="Total matching dishes")
    limit: int
    offset: int
    items: list[DishResponse]


class RestaurantMenuResponse(BaseModel):
    restaurant_id: str
    restaurant_name: str
    is_open: bool
    dish_count: int
    dishes: list[DishResponse]


class HealthResponse(BaseModel):
    status: str
    app: str
    database: str
    detail: str | None = None


# --- Phase 2: Auth & User Profile ---

class UserSignupRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    name: str = Field(..., min_length=1, max_length=150)
    address: str = Field(default="", max_length=500)
    city: str = Field(default="Bengaluru", max_length=100)
    diet: str = Field(default="veg", pattern="^(veg|jain|eggetarian|nonveg)$")
    allergens: list[str] = Field(default_factory=list)
    default_budget: int = Field(default=500, ge=0)


class UserLoginRequest(BaseModel):
    email: str
    password: str


class ProfileUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    address: str | None = Field(default=None, max_length=500)
    city: str | None = Field(default=None, max_length=100)
    diet: str | None = Field(default=None, pattern="^(veg|jain|eggetarian|nonveg)$")
    allergens: list[str] | None = None
    default_budget: int | None = Field(default=None, ge=0)


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    name: str
    address: str
    city: str
    diet: str
    allergens: list[str]
    default_budget: int


class TokenResponse(BaseModel):
    token: str
    token_type: str = "bearer"
    user: UserProfileResponse


# --- Phase 2: Cart ---

class CartAddRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=20)


class CartUpdateRequest(BaseModel):
    quantity: int = Field(..., ge=1, le=20)


class CartItemDetail(BaseModel):
    dish_id: str
    restaurant_id: str
    dish_name: str
    unit_price: int
    quantity: int
    subtotal: int
    veg_type: str
    jain_friendly: bool
    allergens: list[str]


class CartResponse(BaseModel):
    restaurant_id: str | None
    item_count: int
    total_amount: int
    items: list[CartItemDetail]


# --- Phase 2: Orders ---

class OrderPreviewResponse(BaseModel):
    confirmation_id: str
    restaurant_id: str
    item_count: int
    total_amount: int
    estimated_minutes: int
    expires_at: str
    requires_extra_confirm: bool
    items: list[CartItemDetail]


class OrderPlaceRequest(BaseModel):
    confirmation_id: str
    confirmed: bool = Field(
        default=False,
        description="Explicit user confirmation flag; must be true to place order.",
    )
    delivery_address: str | None = None


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dish_id: str
    dish_name: str
    quantity: int
    unit_price: int


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    restaurant_id: str
    restaurant_name: str = ""
    status: str
    total_amount: int
    delivery_address: str
    estimated_minutes: int
    confirmation_id: str
    created_at: str = ""
    cancelled_at: str | None = None
    cancel_reason: str | None = None
    can_cancel: bool = False
    cancel_seconds_remaining: int = 0
    items: list[OrderItemResponse]


class OrderCancelRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=300)


class ReorderResponse(BaseModel):
    restaurant_id: str
    restaurant_name: str
    added_count: int
    skipped_items: list[str]
    cart: CartResponse

