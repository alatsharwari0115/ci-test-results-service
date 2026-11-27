from fastapi import HTTPException
from fastapi import FastAPI
from typing import Literal
from pydantic import BaseModel, Field
from contextlib import asynccontextmanager
import db

@asynccontextmanager
async def lifespan(app):
    db.init_db()
    yield


app = FastAPI(lifespan=lifespan)
VALID = {"test_name": "test_login", "status": "passed", "commit_sha": "abc123", "duration_ms": 120}

class ResultIn(BaseModel):
    test_name: str = Field(min_length=1)
    status: Literal["passed","failed"]
    commit_sha: str
    duration_ms: int  = Field(ge=0)

@app.get("/")
def read_root():
    return {"message": "CI test results service is running"}

@app.get("/health")
def heath():
    return {"status": "ok"}

@app.get("/boom")
def boom():
    raise Exception ("something broken")

@app.get("/unavailable")
def unavailable():
    raise HTTPException(status_code=503, detail="database not reachable")

@app.post("/results",status_code=201)
def add_result(result:ResultIn):
    new_id = db.insert_result(result.test_name,result.status,result.commit_sha,result.duration_ms)
    return {'id':new_id}
   
@app.get("/results")
def get_results():
    return db.list_results()

@app.get("/flaky")
def flaky_tests():
    return db.find_flaky_tests()

@app.get("/flaky/rates")
def flakiness_rates():
    return db.flakiness_rates()

