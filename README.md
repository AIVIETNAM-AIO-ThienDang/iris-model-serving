# Iris Classification API

API phân loại hoa Iris dựa trên bốn số đo của đài hoa và cánh hoa. Mô hình Logistic Regression của scikit-learn dự đoán một trong ba loài `setosa`, `versicolor` hoặc `virginica`. FastAPI trả về nhãn dự đoán, xác suất từng lớp và thời gian suy luận.

Dự án thực hành triển khai mô hình học máy với Docker, kiểm tra trạng thái dịch vụ và ghi log từng lần dự đoán.

## Chạy nhanh bằng Docker

Mở Terminal tại thư mục chứa `Dockerfile` và `main.py`. Đảm bảo Docker Engine đang chạy và cổng 8004 trên máy còn trống.

```bash
docker build -t iris-api:1.0 .
docker run -d --name iris-container -p 127.0.0.1:8004:8004 -v iris-logs:/app/logs iris-api:1.0
docker ps
```

Docker chạy `train_model.py` khi build image để tạo `model.pkl` và `model_meta.json`. Khi container khởi động, FastAPI nạp mô hình vào bộ nhớ và dùng lại cho các request tiếp theo.

Mở [Readiness Check](http://localhost:8004/ready). Khi nhận được `"status": "ready"`, mở [Swagger UI](http://localhost:8004/docs) để thử dự đoán.

## Thử một dự đoán

Trong Swagger UI, chọn **POST /predict → Try it out**, giữ `min_confidence = 0`, nhập JSON sau vào **Request body** rồi nhấn **Execute**. Các số đo tính theo cm và phải lớn hơn 0, tối đa 20.

```json
{
  "sepal_length": 5.1,
  "sepal_width": 3.5,
  "petal_length": 1.4,
  "petal_width": 0.2
}
```

Ví dụ phản hồi HTTP 200 (số liệu minh họa)

```json
{
  "model": "iris-logreg",
  "predicted_label": "setosa",
  "predicted_class": 0,
  "confidence": 0.9816,
  "inference_time_ms": 1.2536,
  "probabilities": [
    {"label": "setosa", "probability": 0.9816},
    {"label": "versicolor", "probability": 0.0184},
    {"label": "virginica", "probability": 0.0}
  ]
}
```

- `confidence` là xác suất lớn nhất mà mô hình gán cho một lớp. Giá trị này chỉ áp dụng cho mẫu vừa gửi.
- `inference_time_ms` đo thời gian thực thi `IrisModel.predict()` bằng `time.perf_counter()`, chưa bao gồm thời gian truyền mạng và xử lý HTTP.
- `min_confidence` là tham số trên URL, nhận giá trị từ 0 đến 1. Thử gửi lại mẫu trên với `POST /predict?min_confidence=1` để kiểm tra lỗi `LOW_CONFIDENCE` khi xác suất cao nhất dưới 1.

## Các endpoint

| Phương thức | Đường dẫn | Chức năng |
|---|---|---|
| GET | `/health` | Kiểm tra API có phản hồi hay không |
| GET | `/ready` | Kiểm tra mô hình và danh sách tên lớp đã được nạp |
| POST | `/predict` | Dự đoán loài hoa cho một mẫu |
| GET | `/models/{model_id}` | Xem thuật toán, bộ dữ liệu và các lớp, ví dụ [iris-logreg](http://localhost:8004/models/iris-logreg) |
| GET | `/debug/boom` | Chủ động tạo lỗi 500 để kiểm tra xử lý ngoại lệ khi phát triển |

### Xử lý lỗi

| HTTP | Mã lỗi | Nguyên nhân |
|---|---|---|
| 400 | `LOW_CONFIDENCE` | Xác suất cao nhất dưới ngưỡng yêu cầu |
| 404 | `MODEL_NOT_FOUND` | Không tìm thấy ID mô hình |
| 422 | `VALIDATION_ERROR` | Dữ liệu đầu vào hoặc tham số truy vấn không hợp lệ |
| 500 | `INTERNAL_ERROR` | Lỗi nội bộ khi xử lý request |

Riêng `/ready` trả về HTTP 503 với `status` là `not_ready` nếu ứng dụng đang chạy nhưng mô hình hoặc danh sách tên lớp chưa sẵn sàng. Nếu nạp mô hình thất bại ngay lúc khởi động, ứng dụng có thể dừng trước khi nhận request.

## Theo dõi và quản lý container

Docker định kỳ gọi `/ready`. Xem trạng thái bằng `docker ps` và theo dõi log bằng lệnh sau.

```bash
docker logs -f iris-container
```

Nhấn **Ctrl + C** để thoát chế độ xem log. Container vẫn hoạt động. Mỗi dự đoán thành công ghi nhãn, độ tin cậy và thời gian suy luận. Dự đoán dưới ngưỡng tạo cảnh báo `WARNING`. Volume `iris-logs` lưu file log tại `/app/logs/app.log` trong container.

| Thao tác | Lệnh |
|---|---|
| Dừng sau khi sử dụng | `docker stop iris-container` |
| Chạy lại container đã dừng | `docker start iris-container` |
| Đọc file log khi container đang chạy | `docker exec iris-container cat /app/logs/app.log` |

## Chạy trực tiếp bằng Python

Có thể dùng Python 3.11 để chạy dự án trên máy. Nếu container đang chiếm cổng 8004, dừng container trước. Từ thư mục chứa `main.py`, chạy các lệnh sau trong PowerShell trên Windows.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python train_model.py
python main.py
```

Trên Linux hoặc macOS, tạo môi trường bằng `python3 -m venv .venv` và kích hoạt bằng `source .venv/bin/activate`, sau đó chạy ba lệnh cuối. Sau lần huấn luyện đầu tiên, có thể dùng lại hai file mô hình bằng cách chạy `python main.py`.

## Tổ chức mã nguồn

| Thành phần | Trách nhiệm |
|---|---|
| `train_model.py` | Huấn luyện Logistic Regression trên bộ dữ liệu Iris và lưu mô hình cùng metadata |
| `main.py` | Khởi tạo FastAPI, quản lý vòng đời mô hình và xử lý ngoại lệ |
| `routers/prediction.py` | Định tuyến request và trả về mã HTTP |
| `schemas/prediction.py` | Kiểm tra dữ liệu đầu vào và định nghĩa phản hồi bằng Pydantic |
| `services/prediction_service.py` | Đo thời gian, kiểm tra ngưỡng tin cậy và ghi log dự đoán |
| `services/errors.py` | Định nghĩa ngoại lệ nghiệp vụ |
| `models/iris_model.py` | Nạp mô hình, dự đoán và giải phóng tài nguyên |
| `core/logger.py` | Cấu hình log trên Terminal và luân chuyển file log |
