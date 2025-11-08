# ============================================
# SERVER.PY SESSION COOKIE FIX
# File: /data/powermind-expense-management-main/backend/server.py
# Location: Inside microsoft_auth function (around line 462-471)
# ============================================

# FIND THIS CODE:
# ----------------
# response = JSONResponse({"success": True, "user": {"id": user_id, "email": email, "name": name, "picture": photo_url}})
# response.set_cookie(
#     key="session_token", 
#     value=session_id, 
#     httponly=True, 
#     samesite="none",
#     secure=True,
#     max_age=86400*7,
#     path="/"
# )

# REPLACE WITH THIS CODE:
# -----------------------
response = JSONResponse({"success": True, "user": {"id": user_id, "email": email, "name": name, "picture": photo_url}})
response.set_cookie(
    key="session_token", 
    value=session_id, 
    httponly=True, 
    samesite="lax",  # ✅ Changed from "none" to "lax" - same-origin, no CORS issues
    secure=True,     # ✅ HTTPS only
    max_age=86400*7, # 7 days
    path="/expense/",  # ✅ Changed from "/" to "/expense/" - scope to subpath
    domain=".petrolofisi.com.tr"  # ✅ Added explicit domain for subdomain support
)

# ============================================
# WHY THESE CHANGES FIX THE 401 ERROR:
# ============================================
# 1. samesite="lax" - Browser sends cookie with same-site requests (your case)
# 2. path="/expense/" - Cookie sent for all /expense/* paths
# 3. domain=".petrolofisi.com.tr" - Works across subdomains
# 4. Previous "samesite=none" required cross-origin setup (not needed here)