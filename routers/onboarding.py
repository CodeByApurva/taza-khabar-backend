from fastapi import APIRouter, HTTPException
from models.schemas import UserProfile
from db.supabase_client import supabase

router = APIRouter(prefix="/onboarding", tags=["Onboarding"])

@router.post("/profile")
async def create_profile(profile: UserProfile):
    """
    Called after the 3-step onboarding flow.
    Saves the user's Impact Profile to Supabase.
    """
    try:
        data = profile.model_dump()
        response = supabase.table("user_profiles").upsert(data).execute()
        return {"message": "Profile saved successfully", "data": response.data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/profile/{user_id}")
async def get_profile(user_id: str):
    """
    Fetches a user's Impact Profile from Supabase.
    """
    try:
        response = supabase.table("user_profiles").select("*").eq("user_id", user_id).execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Profile not found")
        return response.data[0]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/profile/{user_id}")
async def update_profile(user_id: str, profile: UserProfile):
    """
    Updates an existing user's Impact Profile.
    """
    try:
        data = profile.model_dump()
        response = supabase.table("user_profiles").update(data).eq("user_id", user_id).execute()
        return {"message": "Profile updated successfully", "data": response.data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))