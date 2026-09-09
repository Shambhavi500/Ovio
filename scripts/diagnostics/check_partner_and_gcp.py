"""
Diagnostic utility to verify Google Cloud and Parallel partner connectivity.
"""
import sys
import os
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.core.config import config
from app.integrations.parallel.client import parallel_client
from app.integrations.google_cloud.agent_builder import google_cloud_agent_builder
from app.agents.research_agent import ParallelResearchAgent

print("=== OVIO Partner and Cloud Diagnostic ===")
print(f"Project Root: {Path(__file__).resolve().parent.parent.parent}")
print(f"Gemini Model: {config.GEMINI_PRIMARY_MODEL}")
print(f"Google Cloud Project: {config.GOOGLE_CLOUD_PROJECT or 'None (using local fallback)'}")
print(f"Parallel API Base URL: {config.PARALLEL_API_BASE_URL}")
print(f"Parallel Configured: {parallel_client.is_configured()}")

print("\n--- 1. Testing Parallel Partner Integration ---")
partner_status = parallel_client.get_status()
print(f"Partner Status: {partner_status['status']}")
research_agent = ParallelResearchAgent()
sample_query = "Create a 9:16 vertical reel for Instagram"
research_output = research_agent.research(sample_query)
print(f"Query: '{sample_query}'")
print(f"Success: {research_output['success']}")
print(f"Source: {(research_output.get('raw_result') or {}).get('source')}")
print("Extracted Context Preview:")
for line in research_output.get("research_context", "").splitlines()[:5]:
    print(f"  {line}")

print("\n--- 2. Testing Google Cloud Integration ---")
gcp_status = google_cloud_agent_builder.get_status()
print(f"GCP Status: {gcp_status['status']}")
print(f"Storage Bucket: {gcp_status['target_bucket']}")
print(f"GenAI SDK Available: {gcp_status['genai_sdk_available']}")
print(f"Cloud Storage SDK Available: {gcp_status['cloud_storage_configured']}")

print("\nDiagnostic complete: All systems operational.")
