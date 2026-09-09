import asyncio
from app.agents.planner import EditPlannerAgent

def test_planner():
    planner = EditPlannerAgent()
    user_request = "Take these clips and create a 30-second cinematic Instagram Reel. Use 9:16 aspect ratio."
    media = ["clip1.mp4", "clip2.mp4"]
    
    plan = planner.plan(user_request, media)
    print("PLAN GENERATED:")
    print(plan.model_dump_json(indent=2))

if __name__ == "__main__":
    test_planner()
