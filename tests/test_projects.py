
from app.database.database import Database

db = Database()

print("Creating test project...")

project_id = db.create_project(
    "Athena Flight Computer",
    "Avionics development and integration project."
)

subsystem_id = db.add_subsystem(
    project_id,
    "Avionics",
    "Flight computer and telemetry systems."
)

component_id = db.add_component(
    project_id,
    "RP2040 Flight Controller",
    subsystem_id,
    part_number="ATH-FC-001",
    manufacturer="Custom PCB",
    description="Main flight computer."
)

requirement_id = db.add_requirement(
    project_id,
    "ATH-AV-001",
    "Flight data acquisition",
    "The flight computer shall acquire and store flight sensor data.",
    subsystem_id=subsystem_id,
    priority="high",
    verification_method="Test"
)

db.add_interface(
    project_id,
    "Flight Controller to Sensor Bus",
    source_component_id=component_id,
    interface_type="I2C",
    specification="I2C interface. Electrical parameters TBD."
)

db.add_verification_record(
    requirement_id,
    "Test",
    result="not_run",
    notes="Test procedure not yet created."
)

print("\nProjects:", db.list_projects())
print("\nSubsystems:", db.list_subsystems(project_id))
print("\nComponents:", db.list_components(project_id))
print("\nRequirements:", db.list_requirements(project_id))
print("\nInterfaces:", db.list_interfaces(project_id))
print("\nVerification:", db.list_verification_records(requirement_id))

print("\nProject database test completed.")
