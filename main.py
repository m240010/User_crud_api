from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from pymongo import MongoClient
from bson import ObjectId
from typing import Optional


app = FastAPI(title="User CRUD API")


# MongoDB connection using PyMongo
client = MongoClient("mongodb://localhost:27017")


# Database and collection
db = client["user_db"]
users = db["users"]


class UserCreate(BaseModel):
    name: str
    email: str


class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None


def format_user(user):
    return {
        "id": str(user["_id"]),
        "name": user["name"],
        "email": user["email"]
    }





@app.post("/users", status_code=201)
def create_user(user: UserCreate):
    existing_user = users.find_one({"email": user.email})

    if existing_user:
        raise HTTPException(status_code=400, detail="Email already exists")

    user_data = {
        "name": user.name,
        "email": user.email
    }

    result = users.insert_one(user_data)

    return {
        "message": "User created successfully",
        "id": str(result.inserted_id)
    }


@app.get("/users")
def get_all_users():
    all_users = users.find()

    return [format_user(user) for user in all_users]


@app.get("/users/{user_id}")
def get_user(user_id: str):
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=400, detail="Invalid user ID")

    user = users.find_one({"_id": ObjectId(user_id)})

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return format_user(user)


@app.patch("/users/{user_id}")
def update_user(user_id: str, data: UserUpdate):
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=400, detail="Invalid user ID")

    update_fields = {
        key: value
        for key, value in data.model_dump().items()
        if value is not None
    }

    if not update_fields:
        raise HTTPException(status_code=400, detail="No fields provided for update")

    if "email" in update_fields:
        existing_email_user = users.find_one({
            "email": update_fields["email"],
            "_id": {"$ne": ObjectId(user_id)}
        })

        if existing_email_user:
            raise HTTPException(status_code=400, detail="Email already exists")

    result = users.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": update_fields}
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")

    return {"message": "User updated successfully"}


@app.delete("/users/{user_id}")
def delete_user(user_id: str):
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=400, detail="Invalid user ID")

    result = users.delete_one({"_id": ObjectId(user_id)})

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")

    return {"message": "User deleted successfully"}