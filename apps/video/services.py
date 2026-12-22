import logging

from django.utils import timezone

from .models import VideoRoom
from .zoom_client import ZoomAPIError, ZoomClient

logger = logging.getLogger(__name__)


class VideoProvisioningError(Exception):
    pass


def ensure_room(booking):
    """
    Idempotent: create the Zoom meeting, register the two participants, approve them.
    With approval_type=1 nobody can join unless WE registered and approved their email.
    """
    room = VideoRoom.objects.filter(booking=booking).first()
    if room and room.zoom_meeting_id:
        return room
    room = room or VideoRoom.objects.create(booking=booking)

    duration = max(15, int((booking.end - booking.start).total_seconds() // 60))
    try:
        meeting = ZoomClient.request("POST", "/users/me/meetings", json={
            "topic": "Counselling session",
            "type": 2,  # scheduled
            "start_time": booking.start.astimezone(timezone.utc)
                          .strftime("%Y-%m-%dT%H:%M:%SZ"),
            "duration": duration,
            "timezone": "Asia/Kathmandu",
            "agenda": "Online counselling session",
            "settings": {
                "approval_type": 1,              # registration + MANUAL approval
                "registration_type": 1,
                "waiting_room": True,
                "join_before_host": False,
                "mute_upon_entry": True,
                "enforce_login": False,          # clients may have no Zoom account
                "meeting_authentication": False,
                "auto_recording": "none",        # privacy: recording disabled
                "allow_multiple_devices": False, # join link live on one device only
                "show_share_button": False,      # hide in-meeting "share" button
                "registrants_confirmation_email": False,
                "registrants_email_notification": False,
            },
        })
        room.zoom_meeting_id = meeting["id"]
        room.status = VideoRoom.Status.CREATED
        room.provider_meta = {
            "meeting_uuid": meeting.get("uuid"),
            "registration_url": meeting.get("join_url"),  # registration FORM only
            "registrants": {},
        }
        room.save()

        for participant in (booking.user, booking.professional.user):
            info = _register_participant(room, participant)
            room.provider_meta["registrants"][participant.email.lower()] = info
        room.save(update_fields=["provider_meta"])
        return room
    except Exception as exc:
        room.status = VideoRoom.Status.FAILED
        room.save(update_fields=["status"])
        raise VideoProvisioningError("Video room provisioning failed.") from exc


def _register_participant(room, user):
    """Add the user as a registrant and approve them server-side."""
    full_name = user.get_full_name() or user.email
    first, _, last = full_name.partition(" ")
    payload = {"email": user.email, "first_name": first or "-", "last_name": last or "-"}

    try:
        registrant = ZoomClient.request(
            "POST", f"/meetings/{room.zoom_meeting_id}/registrants", json=payload)
    except ZoomAPIError as exc:
        if exc.status_code not in (400, 409):   # e.g. already registered
            raise
        registrant = _lookup_registrant(room, user.email)

    registrant_id = registrant.get("registrant_id") or registrant.get("id")
    try:
        ZoomClient.request(
            "PUT", f"/meetings/{room.zoom_meeting_id}/registrants/status",
            json={"action": "approve",
                  "registrants": [{"id": registrant_id, "email": user.email}]})
    except ZoomAPIError:
        logger.warning("Registrant %s not approved (possibly already approved)",
                       user.email)

    # Unique join URL bound to this email — the ONLY way into this meeting.
    return {"registrant_id": registrant_id, "join_url": registrant["join_url"]}


def _lookup_registrant(room, email):
    data = ZoomClient.request("GET",
                              f"/meetings/{room.zoom_meeting_id}/registrants",
                              params={"page_size": 300})
    for r in data.get("registrants", []):
        if r.get("email", "").lower() == email.lower():
            return r
    raise ZoomAPIError(404, f"Registrant {email} not found")


def join_payload(booking, user):
    """Per-participant join data. Called only by the booking's two participants."""
    try:
        room = ensure_room(booking)

        if user == booking.professional.user:
            meeting = ZoomClient.request("GET", f"/meetings/{room.zoom_meeting_id}")
            return {"role": "host", "url": meeting["start_url"]}

        registrant = room.provider_meta["registrants"].get(user.email.lower())
        if registrant is None:  # e.g. user changed email after provisioning
            registrant = _register_participant(room, user)
            room.provider_meta["registrants"][user.email.lower()] = registrant
            room.save(update_fields=["provider_meta"])
        return {"role": "participant", "url": registrant["join_url"]}
    except VideoProvisioningError:
        raise
    except Exception as exc:
        raise VideoProvisioningError("Video room provisioning failed.") from exc


def end_room(booking):
    room = (VideoRoom.objects
            .filter(booking=booking, zoom_meeting_id__isnull=False)
            .exclude(status=VideoRoom.Status.ENDED).first())
    if not room:
        return
    try:
        ZoomClient.request("PUT", f"/meetings/{room.zoom_meeting_id}/status",
                           json={"action": "end"})
    finally:
        room.status = VideoRoom.Status.ENDED
        room.ended_at = timezone.now()
        room.save(update_fields=["status", "ended_at"])


def delete_room(booking):
    """Optional hygiene: deleting the meeting instantly kills every link."""
    room = VideoRoom.objects.filter(booking=booking,
                                    zoom_meeting_id__isnull=False).first()
    if room:
        ZoomClient.request("DELETE", f"/meetings/{room.zoom_meeting_id}")