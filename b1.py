# Phân tích lỗi
# Test Case 1: Kiểm tra với Đơn hàng không tồn tại
#   - Dữ liệu gửi lên: order_id = 999
#   - Kết quả hiện tại: Trả về mã trạng thái HTTP 200 OK kèm Body {"message": "Order not found"}
#   - Kết quả đúng mong muốn: Trả về mã trạng thái HTTP 404 Not Found kèm dữ liệu lỗi chuẩn hóa qua phong bì BaseResponse.
#   - Lỗi phát hiện: Lỗi thiết lập Mã trạng thái "ảo" (Không tuân thủ đúng tiêu chuẩn thiết kế RESTful API khi dữ liệu không tồn tại).
# Test Case 2: Kiểm tra với Đơn hàng hợp lệ
#   - Dữ liệu gửi lên: order_id = 1
#   - Kết quả hiện tại: Trả về mã trạng thái HTTP 200 OK nhưng Body chứa toàn bộ dữ liệu thô bao gồm cả "profit_margin" và "supplier_id".
#   - Kết quả đúng mong muốn: Trả về mã trạng thái HTTP 200 OK và Body chỉ giữ lại các trường an toàn gồm "id", "customer_name", "total_amount".
#   - Lỗi phát hiện: Lỗi bảo mật thông tin (Lộ dữ liệu nội bộ nhạy cảm là biên lợi nhuận và mã nhà cung ứng ra môi trường API công khai).

from fastapi import FastAPI, status, Request, HTTPException
from datetime import datetime
from pydantic import BaseModel
from typing import Optional, Any
from fastapi.responses import JSONResponse

app = FastAPI()

# Dữ liệu nội bộ trong bộ nhớ tạm - Có chứa các trường nhạy cảm
orders_db = [
    {
        "id": 1,
        "customer_name": "Nguyen Van A",
        "total_amount": 1500000.0,
        "profit_margin": 0.25,      # Nhạy cảm - Cấm lộ!
        "supplier_id": "SUP_DELL_01" # Nhạy cảm - Cấm lộ!
    },
    {
        "id": 2,
        "customer_name": "Tran Thi B",
        "total_amount": 350000.0,
        "profit_margin": 0.30,       # Nhạy cảm - Cấm lộ!
        "supplier_id": "SUP_LOGI_02"  # Nhạy cảm - Cấm lộ!
    }
]

class OrderPublic(BaseModel):
    id: int
    customer_name: str
    total_amount: float

class BaseResponse(BaseModel):
    status_code: int
    message: str
    data: Optional[Any]
    errors: Optional[str]
    timestamp: str
    path: str

def create_response(request: Request, status_code: int, message: str, data = None, errors = None):
    return BaseResponse(
        status_code=status_code,
        message=message,
        data=data,
        errors=errors,
        timestamp=datetime.now().isoformat(),
        path=request.url.path
    )

@app.exception_handler(HTTPException)
def http_exception_handler(request: Request, exc: HTTPException):
    response = create_response(request, exc.status_code, "Fail!", errors=exc.detail)
    return JSONResponse(
        content=response.model_dump(),
        status_code=response.status_code
    )

@app.exception_handler(Exception)
def global_exception_handler(request: Request, exc: Exception):
    response = create_response(request, status.HTTP_500_INTERNAL_SERVER_ERROR, "Failed!", errors=str(exc))
    return JSONResponse(
        content=response.model_dump(),
        status_code=response.status_code
    )

@app.get("/orders/{order_id}")
def get_order_detail(order_id: int, request: Request):
    for order in orders_db:
        if order["id"] == order_id:
            public_data = OrderPublic(
                id=order["id"],
                customer_name=order["customer_name"],
                total_amount=order["total_amount"]
            )
            return create_response(request, status.HTTP_200_OK, "Success!", public_data.model_dump())
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Đơn hàng không tồn tại")