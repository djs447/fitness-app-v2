# Fitness App V2: System Requirements Document

This file is the master copy of the requirements. The Claude Doc it was first written in is a frozen snapshot.

## Introduction

Fitness App V2 is a responsive web application where signed-in Users record Run, Swim, Ride and Other Workouts and share them with the Users who follow them. This document lists what the system must do at launch, at a level that each requirement can later be broken into tickets.

**Scope at launch:** accounts and sign-in, Workouts from .FIT upload or manual entry, Route maps and Metric charts, Follows with three Visibility levels, Likes, Comments, in-app Notifications, Blocking, the Feed, My Workouts, the training Calendar, the Profile with Goals and Stats, and Settings.

**Glossary:** capitalised terms (Workout, Activity Type, Follow, Visibility, Stat and so on) are defined in the project glossary, `CONTEXT.md` at the repository root. This document uses them only in that sense.

**Requirement IDs:** each requirement has an ID of the form `FR-<AREA>-<NNN>` for functional requirements and `NFR-<AREA>-<NNN>` for non-functional ones. IDs are never reused. When a requirement is broken down, its children take the parent ID plus a suffix, for example FR-WKT-002.1.

## Constraints and assumptions

The backend is Django with Django REST Framework, the frontend is React, and the database is PostgreSQL. The project starts from scratch with no existing code.

| ID | Constraint or assumption |
| --- | --- |
| C-001 | The backend uses Django and Django REST Framework and exposes a JSON API. |
| C-002 | The frontend is a React single-page application, written in TypeScript, that talks only to that API. |
| C-003 | Data is stored in PostgreSQL. |
| C-004 | The product is a responsive web app usable in phone browsers. Native mobile apps are out of scope. |
| C-005 | Site operators manage Users and content through the Django admin. There is no separate moderation interface at launch. |
| C-006 | All measurements are stored in SI units and converted for display. |
| C-007 | Map tile provider, hosting platform and FIT parsing library are open decisions, each to be recorded in an ADR when chosen. |
| C-008 | Background work runs on Celery with a Redis broker. |

## FR-AUTH: Authentication and accounts

Every page except sign-up, sign-in, email verification and password reset requires a signed-in User.

| ID | Requirement |
| --- | --- |
| FR-AUTH-001 | A visitor can create an account with a Username, an Email and a password. |
| FR-AUTH-002 | Username and Email are each unique across all Users, compared case-insensitively. |
| FR-AUTH-003 | A User signs in with either their Username or their Email, plus their password. |
| FR-AUTH-004 | A new account must verify its Email through a link sent to it before it can sign in. |
| FR-AUTH-005 | A User can reset a forgotten password through a time-limited link sent to their Email. |
| FR-AUTH-006 | A User can sign out, which ends their session. |
| FR-AUTH-007 | A signed-in User can change their Email (re-verified before it takes effect) and their password (requires the current password). |
| FR-AUTH-008 | A User can delete their account after confirming. Deletion permanently removes the account and everything it owns: Workouts, original files, Likes, Comments, Follows, Goals and Notifications. |
| FR-AUTH-009 | Any request for the Feed, a Workout, a profile or any other User's data from a visitor who is not signed in is refused and redirected to sign-in. |

## FR-SOC: Follows, Visibility and Blocking

A viewer can see a Workout only if its Visibility allows them and neither User has blocked the other. Access is checked on every view, so a change takes effect at once.

| Workout Visibility | Who can see it |
| --- | --- |
| Everyone | Any signed-in User who is not blocked |
| Followers | The owner and the owner's accepted Followers who are not blocked |
| Only Me | The owner only |

| ID | Requirement |
| --- | --- |
| FR-SOC-001 | A User can Follow another User. A Follow is one-way and does not require the other User to follow back. |
| FR-SOC-002 | By default a Follow takes effect immediately. |
| FR-SOC-003 | A User can turn on Approve Followers. While it is on, a new Follow becomes a Follow Request that the User accepts or declines. Pending requests are listed for the User. |
| FR-SOC-004 | A User can unfollow anyone they follow and remove anyone who follows them. |
| FR-SOC-005 | Each User has a Default Visibility (Everyone, Followers or Only Me) applied to every new Workout. It starts as Followers. |
| FR-SOC-006 | The owner can change the Visibility of any single Workout at creation or later. |
| FR-SOC-007 | Visibility is enforced by the API on every request for a Workout, its Route, its Metrics, its Likes and its Comments, using the rules in the table above. |
| FR-SOC-008 | When a viewer loses access (unfollowed, removed, blocked, or Visibility narrowed), they lose it immediately. Likes and Comments they already left stay stored but are hidden from anyone who can no longer see the Workout. |
| FR-SOC-009 | A User can search for other Users by Username or display name. Results exclude Users who have blocked the searcher. |
| FR-SOC-010 | Any profile the viewer can see shows a Follow button reflecting the current state: Follow, Requested or Following. |
| FR-SOC-011 | A User can Block another User. Blocking removes any Follow between them in both directions and any pending Follow Request. |
| FR-SOC-012 | A blocked User cannot see the blocker's profile or Workouts, cannot Follow, Like or Comment on them, and does not find the blocker in search. |
| FR-SOC-013 | A User can see the list of Users they have blocked and unblock any of them. Unblocking does not restore earlier Follows. |

## FR-WKT: Creating and managing Workouts

A Workout is created by uploading one .FIT file or by Manual Entry, and belongs to exactly one User and one Activity Type.

### FIT Upload

| ID | Requirement |
| --- | --- |
| FR-WKT-001 | A User can upload one .FIT file at a time. An accepted file immediately creates one Workout in the Processing status, which becomes Ready or Failed once the file has been read. |
| FR-WKT-002 | The system reads start time, local time zone, duration, distance, Route (if GPS data is present), Indoor flag, and time series of pace or speed, heart rate and cadence (where present) from the file. |
| FR-WKT-003 | The file's sport maps to an Activity Type: running to Run, swimming to Swim, cycling to Ride, and any other single sport to Other. |
| FR-WKT-004 | The Workout from a multisport file becomes Failed, with the reason that multisport files are not yet supported. |
| FR-WKT-005 | When a file's start time and device match an existing Workout of the same User, the new Workout becomes Failed as a duplicate, with a link to the existing Workout. |
| FR-WKT-006 | A file that is not a .FIT file, or is larger than 25 MB, is rejected at upload with a message saying why. No Workout is created for it. |
| FR-WKT-007 | The original file is stored with the Workout. Only the owner can download it. It is kept so Workouts can be re-processed when new Metrics are added. A Workout being re-processed stays Ready and keeps its old data until the new data is complete. If re-processing fails, the old data stays. |
| FR-WKT-008 | A Processing or Failed Workout is visible only to its owner, as a placeholder card at the top of My Workouts. Until it is Ready it does not appear in the Feed, Calendar, Profile, Goals or Stats, and it cannot be Liked or Commented on. |
| FR-WKT-009 | A Failed Workout shows its reason to its owner, who can delete it. A Failed Workout older than 30 days is deleted automatically, together with its file. |

### Manual Entry

| ID | Requirement |
| --- | --- |
| FR-WKT-010 | A User can create a Workout by Manual Entry. Activity Type, start time and duration are required. Distance, Elevation Gain, average heart rate, Indoor flag, title, description, Location, Visibility and allow-comments are optional. |
| FR-WKT-010.1 | The Manual Entry form shows only the Metrics the chosen Activity Type takes, as its definition lists them, and hides those that do not apply to an Indoor Workout. A Swim takes no Elevation Gain, and Elevation Gain is hidden for an Indoor Workout. The server refuses a Metric that does not apply. |
| FR-WKT-010.2 | Distance can be entered in metres, kilometres, yards or miles for any Activity Type. The unit starts at the Activity Type's unit for the User's units preference, for example km for a Run or m for a Swim with metric units. Elevation Gain is entered in metres or feet by the units preference. |
| FR-WKT-010.3 | A Manual Entry takes the browser's time zone as its own. Its start time cannot be in the future. |
| FR-WKT-011 | A Manual Entry Workout has no Route and no time-series Metrics, so it shows no map or charts. |

### Title, description and editing

| ID | Requirement |
| --- | --- |
| FR-WKT-020 | Every Workout has a title, a description, a start time, a duration, an Activity Type, an Indoor flag, a Visibility and an allow-comments setting. |
| FR-WKT-021 | The title defaults to the weekday of the start time in the Workout's local time zone followed by the Activity Type, for example "Saturday Run", "Saturday Swim", "Saturday Ride". For Other it is "Saturday Workout", or the weekday plus the owner's optional label, such as "Saturday Hike". |
| FR-WKT-022 | The description defaults to empty. |
| FR-WKT-023 | The owner can edit the title, description, Activity Type, Other label, Indoor flag, Visibility and allow-comments setting of any Workout. |
| FR-WKT-024 | Recorded data from a FIT Upload (times, Route, distance, Metrics) cannot be edited. Every field of a Manual Entry Workout can be edited. |
| FR-WKT-025 | The owner can hide the Route of any Workout. A hidden Route is not shown or returned by the API to anyone else. |
| FR-WKT-026 | The owner can delete any of their Workouts after confirming. Its file, Likes, Comments and Notifications are deleted with it. |

## FR-MET: Activity Types, Metrics and Routes

Each Activity Type decides which Metrics it shows and in which units, so new sports can be added without changing the others.

| Activity Type | Calendar color | Pace or speed | Cadence unit |
| --- | --- | --- | --- |
| Run | Green | Pace, min/km or min/mi | steps/min |
| Swim | Blue | Pace, min/100 m or min/100 yd | strokes/min |
| Ride | Red | Speed, km/h or mph | rpm |
| Other | Gray | Speed, km/h or mph, if distance is recorded | not shown |

| ID | Requirement |
| --- | --- |
| FR-MET-001 | The system supports the Activity Types Run, Swim, Ride and Other at launch, with the display rules in the table above. |
| FR-MET-002 | Adding a new Activity Type requires only defining its name, color, icon, Metrics and units, plus its FIT sport mapping. No existing Activity Type changes. |
| FR-MET-003 | The Workout page shows its summary: start time, duration, distance, average and best pace or speed, average and maximum heart rate, and average cadence, each where recorded. |
| FR-MET-004 | For a FIT Upload with time-series data, the Workout page shows charts across the session for pace or speed, heart rate and cadence. A chart is omitted when its data is absent. |
| FR-MET-005 | For a Workout with a visible Route, the Workout page shows an interactive map of the Route with start and finish marked. |
| FR-MET-006 | Indoor Workouts, Manual Entry Workouts and Workouts with a hidden Route show no map. |
| FR-MET-007 | All values are shown in the viewer's chosen units, metric or imperial. Each Activity Type's definition names its distance unit in each: for example km or mi for a Run, and m or yd for a Swim. |
| FR-MET-008 | Times are shown in the Workout's local time zone. |

## FR-FEED: Navigation, Feed and My Workouts

After sign-in, a User lands on the Feed and can reach every main area from a persistent navigation bar.

| ID | Requirement |
| --- | --- |
| FR-FEED-001 | A navigation bar on every signed-in page links to the Feed, My Workouts, the Calendar, the User's Profile, Settings, user search, the Notifications bell, and an Add Workout menu. The menu is a "+" button, headed Add Workout, offering FIT Upload and Manual Entry. |
| FR-FEED-002 | The Feed shows the Workouts of every User the viewer follows, plus the viewer's own, filtered to those the viewer can see. |
| FR-FEED-003 | The Feed is ordered by Workout start time, newest first. |
| FR-FEED-004 | The Feed loads 20 Workout Cards at a time and loads the next 20 when the viewer nears the end, until none remain. Paging must not skip or repeat Workouts when new ones are added meanwhile. |
| FR-FEED-005 | A Workout Card shows the owner's display name and avatar, the start time, the Location and Equipment where present, the title, the Activity Type icon and name, quick Metrics (distance, duration, and pace or speed), a Route thumbnail if visible, and the description shortened. Its last row holds a Like button, a Comment button that opens the latest Comments under the card with a box to add one, the Comment count, and the Like count, which opens a list of who Liked it. |
| FR-FEED-005.1 | The Feed and My Workouts show their Workout Cards in a central column, with space on either side kept for future content. Phones show the column alone. |
| FR-FEED-006 | Selecting a Workout Card opens the full Workout page. |
| FR-FEED-007 | A User who follows nobody and has no Workouts sees a prompt to upload or enter a first Workout and to search for people to follow. |
| FR-FEED-008 | My Workouts shows only the signed-in User's Workouts, as Workout Cards with the same layout, ordering and infinite scrolling as the Feed. |
| FR-FEED-009 | My Workouts can be filtered by Activity Type and by date range. |

## FR-INT: Likes, Comments and Notifications

Anyone who can see a Workout can Like it and, unless the owner turned comments off, Comment on it.

| ID | Requirement |
| --- | --- |
| FR-INT-001 | A User can Like any Workout they can see, at most once per Workout, and can remove their Like. |
| FR-INT-002 | The Workout page lists who Liked it, limited to Users the viewer is not blocked by. |
| FR-INT-003 | A User can Comment on any Workout they can see whose allow-comments setting is on. A Comment is plain text of 1 to 500 characters. |
| FR-INT-004 | Comments are shown oldest first under the Workout, with the author's name, avatar and time. |
| FR-INT-005 | A Comment cannot be edited. Its author can delete it, and the Workout owner can delete any Comment on their Workout. |
| FR-INT-006 | The owner can turn allow-comments off or on for any Workout. It is on by default. Turning it off hides the Comment box but keeps existing Comments. |
| FR-INT-007 | A User receives an in-app Notification when someone follows them, sends them a Follow Request, Likes one of their Workouts, or Comments on one. |
| FR-INT-008 | The navigation bar shows a bell with the count of unread Notifications. Opening the list marks them read, and each Notification links to the User or Workout it concerns. |
| FR-INT-009 | No Notification is created for a User's own actions, or for actions by a User they have blocked. |

## FR-CAL: Training Calendar

The Calendar shows the signed-in User's own Workouts as colored markers on a month grid, opening on the current month.

| ID | Requirement |
| --- | --- |
| FR-CAL-001 | The Calendar opens on the current month in the User's time zone. |
| FR-CAL-002 | Previous and next controls move one month at a time, with a way to return to the current month. |
| FR-CAL-003 | Each day with Workouts shows one marker per Workout, in its Activity Type's color (Run green, Swim blue, Ride red, Other gray). A day with several Workouts shows several markers. |
| FR-CAL-004 | A Workout is placed on the day of its start time in the Workout's local time zone. |
| FR-CAL-005 | Selecting a day lists that day's Workouts as Workout Cards. |
| FR-CAL-006 | Weeks start on Monday by default. The User can change the first day of the week in Settings. |
| FR-CAL-007 | A legend shows which color means which Activity Type. Color is never the only signal: each marker also carries its Activity Type in its accessible label. |
| FR-CAL-008 | At launch the Calendar shows only the signed-in User's own Workouts. |

## FR-PROF: Profile, Goals, Stats and Settings

A Profile shows who a User is, the Goals they are working toward and the Stats they chose to show. Settings is where they configure all of it.

### Profile

| ID | Requirement |
| --- | --- |
| FR-PROF-001 | A Profile shows display name, avatar, bio, and follower and following counts to any signed-in User who is not blocked. |
| FR-PROF-002 | A Profile lists that User's Workouts as Workout Cards, limited to those the viewer can see. |
| FR-PROF-003 | Goals and Stats on a Profile have their own Visibility (Everyone, Followers or Only Me), default Followers. The owner always sees their own. |
| FR-PROF-004 | A User can open the lists of their own followers and of the Users they follow. |

### Goals

| ID | Requirement |
| --- | --- |
| FR-PROF-010 | A User can create, edit and delete any number of Goals. |
| FR-PROF-011 | A Measurable Goal has a measure (distance, duration or number of Workouts), a target value, a period (week, month or year) and an optional Activity Type. Example: run 100 km each month. |
| FR-PROF-012 | A Measurable Goal repeats every period. Its progress for the current period is calculated from the User's Workouts and shown as a progress bar with the value and target. |
| FR-PROF-013 | A Freeform Goal has a text title, an optional target date and an optional note. Example: Run the Boston Marathon. The system does not track its progress. |
| FR-PROF-014 | The owner can mark a Freeform Goal achieved. Achieved Goals stay on the Profile in an Achieved list. |

### Stats

| ID | Requirement |
| --- | --- |
| FR-PROF-020 | The system offers a Stat Catalog. Each User switches each Stat on or off for their Profile. |
| FR-PROF-021 | These Stats are on by default: pace over time, heart rate over time, pace overall, distance overall, and duration overall. |
| FR-PROF-022 | Pace over time and heart rate over time are charts of the average per Workout across the last 12 weeks. |
| FR-PROF-023 | Pace overall is the average pace across all Workouts. Distance overall and duration overall are lifetime totals. |
| FR-PROF-024 | Pace-based Stats are always calculated and shown per Activity Type, never blended across sports. Other Stats can be shown overall or for one Activity Type. |
| FR-PROF-025 | The catalog also offers total Workouts, Workouts per week (average over the last 12 weeks) and current streak (consecutive weeks with at least one Workout), off by default. |

### Settings

| ID | Requirement |
| --- | --- |
| FR-PROF-030 | Profile settings: display name, avatar and bio. |
| FR-PROF-031 | Account settings: change Email, change password, delete account (see FR-AUTH-007 and FR-AUTH-008). |
| FR-PROF-032 | Privacy settings: Default Visibility, Approve Followers, Goals and Stats Visibility, and the blocked-users list. |
| FR-PROF-033 | Preferences: units (metric or imperial, default metric), first day of week, time zone. |
| FR-PROF-034 | Profile Stats settings: switch each Stat in the Stat Catalog on or off and choose overall or a single Activity Type where allowed. |

## NFR: Non-functional requirements

The launch targets about 1,000 Users, with best-effort uptime and no formal SLA.

| ID | Requirement |
| --- | --- |
| NFR-PERF-001 | A Feed or My Workouts page of 20 Workout Cards returns within 1 second at launch scale. |
| NFR-PERF-002 | A .FIT file of up to 25 MB is processed and its Workout is Ready within 10 seconds of upload. |
| NFR-PERF-003 | The system supports about 1,000 Users without redesign. |
| NFR-SEC-001 | All traffic uses HTTPS. |
| NFR-SEC-002 | Passwords are stored only as hashes using Django's password hashing (PBKDF2 or Argon2). |
| NFR-SEC-003 | Sign-in, sign-up and password-reset requests are rate-limited per account and per IP address. |
| NFR-SEC-004 | A session expires after 2 weeks without activity. |
| NFR-SEC-005 | Every API endpoint enforces authentication and the Visibility and Blocking rules on the server, never only in the frontend. |
| NFR-SEC-006 | Original .FIT files are not publicly addressable and are served only to their owner. |
| NFR-ACC-001 | The interface meets WCAG 2.1 AA. |
| NFR-COMP-001 | The interface works on the latest two versions of Chrome, Safari, Firefox and Edge, on desktop and phone screen sizes. |
| NFR-AVAIL-001 | Uptime is best effort. Data is backed up daily. |

## Future requirements and open decisions

These are deliberately out of launch scope. The launch design should not prevent them.

| ID | Future requirement |
| --- | --- |
| FUT-001 | Email notifications for Follows, Follow Requests, Likes and Comments. |
| FUT-002 | Two-factor authentication and social sign-in. |
| FUT-003 | Privacy zones that hide the part of a Route near saved addresses. |
| FUT-004 | Multisport .FIT files (for example triathlon) as linked Workouts. |
| FUT-005 | Uploading several .FIT files at once. |
| FUT-006 | Reporting Comments, Workouts or Users to site operators, with a moderation interface. |
| FUT-007 | Exporting all of a User's data. |
| FUT-008 | Editing Comments. |
| FUT-009 | Filters on the Feed, and viewing other Users' Calendars. |
| FUT-010 | More Activity Types beyond Run, Swim, Ride and Other. |
| FUT-011 | Native mobile apps. |
| FUT-012 | Gear tracking: the shoes, bikes and other equipment a User owns, assigned to Workouts, with distance totals per item. Until then, Equipment is only the recording device read from a .FIT file. |
| FUT-013 | A Location filled in automatically for FIT Uploads, by reverse-geocoding the start of the Route. Until then, Location is typed by the owner. Needs decision OD-004. |

| ID | Open decision | Recorded as |
| --- | --- | --- |
| OD-001 | Map tile provider for Routes and thumbnails | Resolved: OpenStreetMap tiles, line-only thumbnails (ADR-0004) |
| OD-002 | Hosting platform and file storage for original .FIT files | Open; storage interface fixed by ADR-0003 |
| OD-003 | Library used to parse .FIT files | Resolved: fitdecode (ADR-0002) |
| OD-004 | Reverse-geocoding service for Locations of FIT Uploads (FUT-013) | ADR when chosen |
