from fastapi import APIRouter

from app.api.v1.endpoints import (
    ai,
    audit_logs,
    auth,
    health,
    organizations,
    policies,
    scans,
    security_rules,
    threat_intel,
)

api_router = APIRouter()

# Register endpoint routes
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(organizations.router, prefix="/organizations", tags=["Organizations"])
api_router.include_router(policies.router, prefix="/policies", tags=["Policy Management"])
api_router.include_router(security_rules.router, prefix="/rules", tags=["Security Rules"])
api_router.include_router(scans.router, prefix="/scans", tags=["AI Security Scans"])
api_router.include_router(audit_logs.router, prefix="/audit-logs", tags=["Audit Logs"])
api_router.include_router(ai.router, prefix="/ai", tags=["AI Provider"])
api_router.include_router(threat_intel.router, prefix="/threat-intel", tags=["Threat Intelligence Network"])
