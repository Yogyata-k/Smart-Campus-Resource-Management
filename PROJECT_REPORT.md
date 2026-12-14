# Smart Campus Resource Management System — Project Report

## 1. Introduction

Educational institutions manage classrooms, computer laboratories, seminar halls and other shared facilities. When booking information is scattered across messages or paper registers, double-booking, poor visibility and manual reporting can occur. This project provides a small centralized system for maintaining campus resources and scheduling their use.

## 2. Objectives

1. Maintain a structured catalogue of campus resources.
2. Allow students to create accounts and request resource bookings.
3. Give administrators resource-management and booking-oversight capabilities.
4. Detect overlapping reservations before confirming a booking.
5. Preserve cancellation history.
6. Summarize booking activity using tabular analysis and charts.

## 3. Scope and modules

### Authentication
Students register with a name, email and password. Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes rather than plain text. The demonstration administrator account is created locally for testing.

### Resource management
Administrators can add resources with a unique code, type, capacity and location. Resources can be searched using linear search or binary search. Deactivation is used instead of deleting records, preserving references from past bookings.

### Booking management
A student selects a resource, date, start time, end time and purpose. Input validation rejects past dates, malformed times and end times that are not later than start times. A booking is rejected if another confirmed booking overlaps the requested slot for the same resource and date.

### Booking history
SQLite assigns each booking a primary-key ID. Cancellation changes the booking status to `cancelled` instead of deleting the row. Students can cancel their own bookings; administrators can cancel any active booking.

### Analytics
Pandas creates resource summaries and Matplotlib displays booking counts. Total booked hours are calculated from start and end times. A utilization percentage is intentionally not reported because the system does not yet store each facility's available operating hours.

## 4. Technology used

- Python for application logic.
- SQLite for relational data storage.
- Streamlit for the web interface.
- Pandas for tabular analysis.
- Matplotlib for visualizations.
- `unittest` for automated tests.

## 5. Database design

The database contains three main tables:

- **users** (`user_id`, `name`, `email`, `password_hash`, `role`, `created_at`)
- **resources** (`resource_id`, `code`, `name`, `resource_type`, `capacity`, `location`, `is_active`, `created_at`)
- **bookings** (`booking_id`, `resource_id`, `user_id`, `booking_date`, `start_time`, `end_time`, `purpose`, `status`, `created_at`)

Foreign keys connect bookings to users and resources. An index on resource, date and status supports conflict checks.

## 6. Conflict detection logic

Two time intervals overlap when the existing booking starts before the requested booking ends and the existing booking ends after the requested booking starts:

`existing_start < requested_end AND existing_end > requested_start`

This permits back-to-back bookings, such as 09:00–10:00 followed by 10:00–11:00, while rejecting intersecting time slots.

## 7. Testing

The automated tests cover duplicate resource-code rejection, successful booking creation, overlapping-booking rejection, invalid time ranges, and cancellation-history retention. Run them with `python -m unittest discover -s tests -v`.

## 8. Limitations

- The administrator demo password is intended only for local testing.
- Email verification, password reset, and institutional single sign-on are not included.
- Operating hours and maintenance windows are not configured.
- Utilization percentage and predictive recommendations are not implemented.
- The app is an educational prototype and should not be deployed with real student records without a security and privacy review.

## 9. Future enhancements

- Configure operating hours and maintenance periods to calculate true utilization rates.
- Add email notifications and approval workflows.
- Add resource recommendations based on capacity, type and requested time.
- Add audit logs, database backups and deployment secrets management.
- Add automated browser tests and deploy behind institutional authentication.

## 10. Conclusion

The project demonstrates a practical use of Python, relational databases, authentication, validation, scheduling logic and data visualization. It provides an extensible foundation for a campus resource booking workflow.
