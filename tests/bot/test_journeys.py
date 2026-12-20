from bot.handlers import notifications as notification_handler
from bot.handlers import profile as profile_handler
from bot.handlers import registration as registration_handler
from bot.handlers import requests as requests_handler
from bot.handlers import resources as resources_handler
from bot.handlers import search as search_handler
from bot.handlers import settings as settings_handler
from bot.handlers import start as start_handler
from bot.handlers import upload as upload_handler
from bot.states.registration import Registration
from bot.states.upload import UploadFlow
from tests.bot.conftest import FakeBot, FakeCallback, FakeMessage, http_error, texts


class CommandArgs:
    def __init__(self, args: str | None) -> None:
        self.args = args


async def test_start_and_full_name_registration_entry(api, state, message):
    await start_handler.start(message, state)
    assert texts(message) == [
        (
            "Welcome to SCML - Smart Course Material Library.\n"
            "This registration setup will guide you through university, faculty, department, year, and semester."
        ),
        "What is your full name?",
    ]
    assert await state.get_state() == Registration.waiting_full_name

    invalid = FakeMessage("x")
    await start_handler.full_name(invalid, state)
    assert texts(invalid) == ["Please send a valid full name."]
    assert api.get_calls == []

    api.set_get("/api/v1/universities", [{"id": "u1", "name": "Arba Minch University"}])
    named = FakeMessage("  Ada Lovelace  ", user_id=42)
    await start_handler.full_name(named, state)
    assert texts(named) == ["Choose your university:"]
    assert await state.get_data() == {"full_name": "Ada Lovelace"}
    assert await state.get_state() == Registration.waiting_university
    assert api.telegram_id == 42
    assert api.get_calls == [("/api/v1/universities", None)]
    assert api.close_calls == 1

    buttons = named.answers[0][1].inline_keyboard[0]
    assert buttons[0].text == "Arba Minch University"
    assert buttons[0].callback_data == "reg:uni:u1"


async def test_university_and_department_selection(api, state, message):
    api.set_get("/api/v1/universities/u1/faculties", [{"id": "f1", "name": "Computing"}])
    api.set_get("/api/v1/faculties/f1/departments", [{"id": "d1", "name": "Computer Science"}])

    await registration_handler.pick_university(FakeCallback("reg:uni:u1", message), state)
    assert texts(message) == ["Choose a faculty or college:"]
    assert await state.get_data() == {"university_id": "u1"}
    assert await state.get_state() == Registration.waiting_faculty
    assert [path for path, _ in api.get_calls] == ["/api/v1/universities/u1/faculties"]
    assert message.answers[0][1].inline_keyboard[0][0].callback_data == "reg:fac:f1"

    await registration_handler.pick_faculty(FakeCallback("reg:fac:f1", message), state)
    assert texts(message)[-1] == "Choose your department:"
    assert await state.get_data() == {"university_id": "u1", "faculty_id": "f1"}
    assert await state.get_state() == Registration.waiting_department
    assert message.answers[-1][1].inline_keyboard[0][0].callback_data == "reg:dep:d1"

    api.set_get("/api/v1/departments/d1/years", [{"id": "y1", "name": "Year 1"}])
    await registration_handler.pick_department(FakeCallback("reg:dep:d1", message), state)
    assert texts(message)[-1] == "Choose your academic year:"
    assert await state.get_state() == Registration.waiting_year
    assert message.answers[-1][1].inline_keyboard[0][0].callback_data == "reg:year:y1"

    api.set_get("/api/v1/years/y1/semesters", [{"id": "s1", "name": "Semester I"}])
    await registration_handler.pick_year(FakeCallback("reg:year:y1", message), state)
    assert texts(message)[-1] == "Choose your semester:"
    assert await state.get_state() == Registration.waiting_semester
    assert message.answers[-1][1].inline_keyboard[0][0].callback_data == "reg:sem:s1"
    assert await state.get_data() == {
        "university_id": "u1",
        "faculty_id": "f1",
        "department_id": "d1",
        "year_id": "y1",
    }


async def test_registration_finish_posts_verified_profile(api, state, message):
    await state.update_data(
        full_name="Ada Lovelace",
        university_id="u1",
        department_id="d1",
        year_id="y1",
    )
    api.set_post("/api/v1/students/register", {"points": 10, "id": "user-1"})

    await registration_handler.finish_registration(FakeCallback("reg:sem:s1", message, user_id=42), state)
    assert api.post_calls == [
        (
            "/api/v1/students/register",
            {
                "telegram_id": 42,
                "full_name": "Ada Lovelace",
                "university_id": "u1",
                "department_id": "d1",
                "academic_year_id": "y1",
                "semester_id": "s1",
            },
        )
    ]
    assert texts(message) == ["Registered. Your points: 10"]
    assert await state.get_state() is None


async def test_malformed_semester_callback_aborts_registration(api, state, message):
    await state.set_state(Registration.waiting_semester)
    await registration_handler.finish_registration(FakeCallback("reg:sem:broken", message), state)
    assert texts(message) == ["That semester is no longer available. Send /start to try again."]
    assert await state.get_state() is None
    assert api.post_calls == []


async def test_courses_command_formats_and_handles_missing_profile(api, message):
    api.set_get("/api/v1/students/me/dashboard", {
        "relevant_courses": [{"id": "c1", "code": "CS101", "name": "Data Structures"}]
    })
    await resources_handler.courses(message)
    assert texts(message) == [
        (
            "📚 <b>Your Courses</b>\n\n"
            "1. <b>CS101</b> — Data Structures\n"
            "ID: <code>c1</code>"
        )
    ]

    empty = FakeMessage()
    api.set_get("/api/v1/students/me/dashboard", {"relevant_courses": []})
    await resources_handler.courses(empty)
    assert texts(empty) == ["No courses found for your semester yet."]

    denied = FakeMessage()
    api.set_get("/api/v1/students/me/dashboard", http_error(404))
    await resources_handler.courses(denied)
    assert texts(denied) == ["Create your profile with /start first."]


async def test_course_command_requires_id_and_lists_published_materials(api, message):
    await resources_handler.course_dashboard(message, CommandArgs(None))
    assert texts(message) == ["Usage: /course <course-id>"]

    api.set_get("/api/v1/courses/c1/dashboard", {
        "course": {"code": "CS101", "name": "Data Structures"},
        "categories": [
            {"name": "Notes", "resources": [{"title": "Trees"}, {"title": "Graphs"}]},
            {"name": "Exams", "resources": []},
        ],
    })
    filled = FakeMessage()
    await resources_handler.course_dashboard(filled, CommandArgs("c1"))
    assert texts(filled) == ["CS101 Data Structures\n\nNotes:\n  • Trees\n  • Graphs\n"]
    assert api.get_calls[0][0] == "/api/v1/courses/c1/dashboard"


async def test_all_main_menu_labels_are_accepted(api, state):
    api.set_get("/api/v1/students/me/dashboard", {
        "profile": {"full_name": "Ada", "points": 0},
        "relevant_courses": [],
    })
    api.set_get("/api/v1/requests?mine=true", [])
    api.set_get("/api/v1/students/me", {
        "notify_uploads": True,
        "notify_requests": True,
        "notify_moderation": True,
    })
    api.set_get("/api/v1/notifications", [])
    labels = [
        "🎓 My Profile",
        "📚 My Courses",
        "🔎 Search",
        "⬆️ Upload",
        "📝 Requests",
        "⚙️ Settings",
        "🔔 Notifications",
        "❓ Help",
    ]
    for label in labels:
        await start_handler.menu_action(FakeMessage(label), state)


async def test_main_menu_inline_callbacks(api, state, message):
    await start_handler.menu_open_callback(FakeCallback("menu:open", message))
    assert "SCML Main Menu" in texts(message)[-1]

    await start_handler.menu_help_callback(FakeCallback("menu:help", message))
    assert "How to use SCML" in texts(message)[-1]

    await search_handler.search_prompt_callback(FakeCallback("search:prompt", message), state)
    assert await state.get_state() == search_handler.SearchFlow.waiting_query


async def test_section_inline_callbacks(api, state, message):
    api.set_get("/api/v1/requests?mine=true", [])
    await requests_handler.requests_refresh_callback(FakeCallback("requests:list", message))
    assert texts(message)[-1] == "You have no active requests."

    api.set_get("/api/v1/notifications", [])
    await notification_handler.notifications_refresh_callback(FakeCallback("notifications:list", message))
    assert texts(message)[-1] == "🔔 <b>No notifications yet.</b>"

    await profile_handler.profile_edit_callback(FakeCallback("profile:edit", message), state)
    assert await state.get_state() == profile_handler.ProfileName.waiting_name

    await settings_handler.settings_toggle_callback(
        FakeCallback("settings:notify_uploads:on", message)
    )


async def test_search_menu_action_sets_search_prompt(api, state):
    await start_handler.menu_action(FakeMessage("Search"), state)
    assert await state.get_state() == search_handler.SearchFlow.waiting_query


async def test_search_command_usage_results_and_empty_state(api, message):
    prompt = FakeMessage("/search")
    await search_handler.search(prompt)
    assert api.get_calls == []
    assert texts(prompt) == [
        (
            "🔎 <b>What would you like to find?</b>\n"
            "Send a course name, resource title, or topic."
        )
    ]

    api.set_get("/api/v1/search", {
        "resources": [{"title": "Trees", "subtitle": "CS101 · Notes"}],
        "courses": [{"title": "CS101 Data Structures", "subtitle": " Computer Science"}],
    })
    found = FakeMessage("/search trees")
    await search_handler.search(found)
    assert texts(found) == [
        (
            "🔎 <b>Search Results</b>\n\nTrees (CS101 · Notes)\n\n"
            "CS101 Data Structures ( Computer Science)"
        )
    ]
    assert api.get_calls == [("/api/v1/search", {"q": "trees", "limit": 10})]

    api.set_get("/api/v1/search", {"resources": [], "courses": []})
    empty = FakeMessage("/search nothing")
    await search_handler.search(empty)
    assert texts(empty) == [
        "🔎 <b>No results found</b>\nTry a shorter or more general search."
    ]


async def test_requests_command_sends_one_message_per_item(api, message):
    api.set_get("/api/v1/requests?mine=true", [])
    await requests_handler.list_requests(message)
    assert texts(message) == ["You have no active requests."]

    api.set_get("/api/v1/requests?mine=true", [
        {"id": "r1", "status": "open", "title": "Chapter 4 notes"},
        {"id": "r2", "status": "duplicate", "title": "Past paper"},
    ])
    listed = FakeMessage()
    await requests_handler.list_requests(listed)
    assert texts(listed) == ["#r1 [open] Chapter 4 notes", "#r2 [duplicate] Past paper"]


async def test_upload_flow_enforces_attestation_and_sends_file(api, state):
    api.set_get("/api/v1/students/me/dashboard", {
        "relevant_courses": [{"id": "c1", "code": "CS101", "name": "Data Structures"}]
    })
    start = FakeMessage("/upload", user_id=42)
    await upload_handler.start_upload(start, state)
    assert texts(start) == ["Choose the course:"]
    assert await state.get_state() == UploadFlow.waiting_course

    api.set_get("/api/v1/courses/c1", {"id": "c1", "university_id": "u1"})
    api.set_get("/api/v1/universities/u1/categories", [{"id": "cat1", "name": "Notes"}])
    course_message = FakeMessage()
    await upload_handler.pick_course(FakeCallback("up:course:c1", course_message), state)
    assert texts(course_message) == ["Choose a category:"]
    assert await state.get_data() == {"course_id": "c1"}
    assert course_message.answers[0][1].inline_keyboard[0][0].callback_data == "up:category:cat1"

    category_message = FakeMessage()
    await upload_handler.pick_category(FakeCallback("up:category:cat1", category_message), state)
    assert texts(category_message) == ["Send the material title:"]

    short = FakeMessage("ab")
    await upload_handler.get_title(short, state)
    assert texts(short) == ["Use a title with at least 3 characters."]

    titled = FakeMessage("Trees and graphs")
    await upload_handler.get_title(titled, state)
    assert texts(titled) == ["Confirm that you own this material or may legally share it:"]
    assert titled.answers[0][1].inline_keyboard[0][0].callback_data == "up:attest:yes"

    cancelled = FakeMessage()
    await upload_handler.get_attestation(FakeCallback("up:attest:no", cancelled), state)
    assert texts(cancelled) == ["Upload cancelled."]
    assert await state.get_state() is None
    assert api.upload_calls == []

    await upload_handler.start_upload(FakeMessage("/upload"), state)
    await upload_handler.pick_course(FakeCallback("up:course:c1", FakeMessage()), state)
    await upload_handler.pick_category(FakeCallback("up:category:cat1", FakeMessage()), state)
    await upload_handler.get_title(FakeMessage("Trees and graphs"), state)
    confirmed = FakeMessage()
    await upload_handler.get_attestation(FakeCallback("up:attest:yes", confirmed), state)
    assert texts(confirmed) == ["Send the file as a document:"]
    assert await state.get_data() == {
        "course_id": "c1",
        "category_id": "cat1",
        "title": "Trees and graphs",
        "copyright_attestation": True,
    }

    document = type("Document", (), {"file_name": "notes.pdf", "mime_type": "application/pdf"})()
    uploaded = FakeMessage(document=document, bot=FakeBot(b"%PDF-1.7 test"))
    await upload_handler.get_file(uploaded, state)
    assert texts(uploaded) == ["Upload received for review. Status: pending"]
    assert api.upload_calls == [
        {
            "path": "/api/v1/uploads",
            "fields": {
                "course_id": "c1",
                "category_id": "cat1",
                "title": "Trees and graphs",
                "description": "",
                "topic": "",
                "copyright_attestation": "true",
            },
            "filename": "notes.pdf",
            "content": b"%PDF-1.7 test",
            "content_type": "application/pdf",
        }
    ]
    assert await state.get_state() is None


async def test_upload_requires_document_and_surfaces_api_errors(api, state):
    no_document = FakeMessage("here")
    await upload_handler.get_file(no_document, state)
    assert texts(no_document) == ["Send the material as a document."]

    await state.update_data(course_id="c1", category_id="cat1", title="Trees", copyright_attestation=True)
    document = type("Document", (), {"file_name": "notes.pdf", "mime_type": "application/pdf"})()
    failed = FakeMessage(document=document, bot=FakeBot())
    api.upload_response = http_error(400, "POST")
    await upload_handler.get_file(failed, state)
    assert texts(failed) == ["Bad Request"]


async def test_edit_and_remove_profile_name(api, state, message):
    await profile_handler.edit_name(message, state)
    assert texts(message) == ["Send the new student name:"]
    assert await state.get_state() == profile_handler.ProfileName.waiting_name

    invalid = FakeMessage("x")
    await profile_handler.save_name(invalid, state)
    assert texts(invalid) == ["Please enter at least 2 characters."]

    valid = FakeMessage("Grace Hopper", user_id=42)
    await profile_handler.save_name(valid, state)
    assert api.patch_calls == [("/api/v1/students/me", {"full_name": "Grace Hopper"})]
    assert texts(valid) == ["Name updated to: Grace Hopper"]
    assert await state.get_state() is None

    removed = FakeMessage(user_id=42)
    await profile_handler.remove_name(removed)
    assert texts(removed) == ["Student name removed."]


async def test_profile_and_notification_commands(api, message):
    api.set_get("/api/v1/students/me/dashboard", {
        "profile": {
            "full_name": "Ada",
            "university_name": "AMU",
            "department_name": "Computer Science",
            "points": 10,
        },
        "relevant_courses": [{"id": "c1"}],
    })
    await profile_handler.profile(message)
    assert texts(message) == [
        (
            "🎓 <b>Your Student Profile</b>\n\n"
            "👤 <b>Name:</b> Ada\n"
            "🏫 <b>University:</b> AMU\n"
            "🏛️ <b>Department:</b> Computer Science\n"
            "⭐ <b>Points:</b> 10\n"
            "📚 <b>Relevant courses:</b> 1"
        )
    ]

    api.set_get("/api/v1/students/me/dashboard", http_error(401))
    denied = FakeMessage()
    await profile_handler.profile(denied)
    assert texts(denied) == ["Create your profile with /start first."]

    api.set_get("/api/v1/notifications", [
        {"title": "Approved", "body": "Your file is live."},
        {"title": "Requested", "body": "Classmates need a file."},
    ])
    notices = FakeMessage()
    await notification_handler.notifications(notices)
    assert texts(notices) == ["Approved\nYour file is live.", "Requested\nClassmates need a file."]

    api.set_get("/api/v1/notifications", [])
    empty = FakeMessage()
    await notification_handler.notifications(empty)
    assert texts(empty) == ["🔔 <b>No notifications yet.</b>"]
