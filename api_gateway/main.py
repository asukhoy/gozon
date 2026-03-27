from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Path, Depends, Request
import httpx
from typing import Any, Optional

from config import settings
from request_models import CreateRequest, DepositRequest
import uuid

http_client = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global http_client

    http_client = httpx.AsyncClient()

    yield

    await http_client.aclose()


app = FastAPI(title="API Gateway", lifespan=lifespan)


async def get_http_client() -> httpx.AsyncClient:
    global http_client
    if not http_client:
        raise RuntimeError("No http client available")
    return http_client


async def make_request(
        client: httpx.AsyncClient,
        service_url: str,
        request: Request,
        path: str,
        json_body: Optional[Any] = None
):
    url = f"{service_url}/{path}"

    headers = {
        k: v for k, v in request.headers.items()
        if k.lower() not in ("host", "content-length")
    }

    kwargs = {
        'method': request.method,
        'url': url,
        'headers': headers,
        'params': request.query_params
    }

    if json_body:
        kwargs['json'] = json_body.model_dump(mode='json') if hasattr(json_body, 'model_dump') else json_body
    else:
        kwargs['content'] = await request.body()

    try:
        response = await client.request(**kwargs)

        if response.status_code >= 500:
            raise HTTPException(
                status_code=502,
                detail=f"Microservice error: {response.text}"
            )

        if response.status_code >= 400:
            raise HTTPException(
                status_code=response.status_code,
                detail=response.json() if response.headers.get(
                    "content-type") == "application/json" else response.text
            )

        return response.json()

    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/accounts/create")
async def create_account(request: Request, client: httpx.AsyncClient = Depends(get_http_client)):
    return await make_request(
        client=client,
        service_url=settings.PAYMENT_SERVICE_URL,
        request=request,
        path="accounts/create"
    )


@app.post("/accounts/deposit")
async def deposit(
    data: DepositRequest,
    request: Request,
    client: httpx.AsyncClient = Depends(get_http_client)
):
    return await make_request(
        client=client,
        service_url=settings.PAYMENT_SERVICE_URL,
        request=request,
        path="accounts/deposit",
        json_body=data
    )


@app.get("/orders/{user_id}")
async def get_orders(
    request: Request,
    user_id: uuid.UUID = Path(...),
    client: httpx.AsyncClient = Depends(get_http_client)
):
    return await make_request(
        client=client,
        service_url=settings.ORDER_SERVICE_URL,
        request=request,
        path=f"orders/{user_id}"
    )


@app.get("/orders/{order_id}/status")
async def get_order_status(
    request: Request,
    order_id: uuid.UUID = Path(...),
    client: httpx.AsyncClient = Depends(get_http_client)
):
    return await make_request(
        client=client,
        service_url=settings.ORDER_SERVICE_URL,
        request=request,
        path=f"orders/{order_id}/status"
    )


@app.post("/orders/create")
async def create_order(
        data: CreateRequest,
        request: Request,
        client: httpx.AsyncClient = Depends(get_http_client),
):
    return await make_request(
        client=client,
        service_url=settings.ORDER_SERVICE_URL,
        request=request,
        path="orders/create",
        json_body=data
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run('main:app', host="0.0.0.0", port=5000, reload=True)
