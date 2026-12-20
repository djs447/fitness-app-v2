# Fitness App: Domain Glossary

The shared language for this project. Definitions only; requirements live in the SRD.

## User
A person with an account, identified by a unique **Username** and a unique **Email** (both case-insensitive). Signs in with either one plus a password.

## Activity Type
A sport the system can record, such as Run, Swim or Ride. Each Activity Type decides which **Metrics** a Workout of that type shows and in which units. New sports are added as new Activity Types.
_Avoid_: "activity" on its own (ambiguous with Workout), "sport type".

## Workout
One recorded session of a single Activity Type, owned by one User. Created either by **FIT Upload** or by **Manual Entry**. Has a title, a description, a start time (in the Workout's local time zone), a duration and a **Visibility**.
_Avoid_: "activity" for a single session.

## FIT Upload
A Workout created from one .FIT file. It exists from the moment the file is accepted and starts in the **Processing** status. Its recorded data (times, route, metrics) cannot be edited.

## Processing Status
How far a Workout's file has been read:
- **Processing**: the file is being read. The Workout has no start time, Metrics or Route yet.
- **Ready**: the Workout is complete. Every Manual Entry is Ready from the start.
- **Failed**: the file could not become a Workout (for example a duplicate or a multisport file). Carries the reason.

Only a Ready Workout is seen by anyone but its owner, appears in the Feed, Calendar, Profile, Goals or Stats, or takes Likes and Comments. A Ready Workout that is re-processed stays Ready.
_Avoid_: "rendering", "import" for this state.

## Manual Entry
A Workout typed in by its owner. It has no route or time-series metrics, and every field can be edited.

## Metric
A measured quantity of a Workout, such as pace, speed, heart rate or cadence. Shown per Activity Type: Runs show pace (per km/mi), Swims show pace (per 100 m/yd), Rides show speed. Cadence is steps/min, strokes/min or rpm by type.

## Elevation Gain
The total climb of a Workout, a Metric. Taken by Activity Types whose definition lists it (not Swim), and not shown for an Indoor Workout.
_Avoid_: "elevation" alone, "ascent".

## Location
Where a Workout took place, as a place name such as "Boulder, CO". Typed by the owner.

## Equipment
The device that recorded a FIT Upload, such as a watch or bike computer. A Manual Entry has none.
_Avoid_: "gear" (reserved for things a User owns, a future idea).

## Indoor
A flag on a Workout recorded without moving through space (treadmill, trainer, pool). Taken from the FIT file or set by hand. An Indoor Workout has no Route. It is not a separate Activity Type.

## Route
The geographic track of a Workout, drawn as a map. Only FIT Uploads with GPS data have one; the owner can hide it.

## Visibility
Who can see a Workout: **Everyone** (any signed-in User), **Followers**, or **Only Me**. Each User has a **Default Visibility** applied to new Workouts, which can be overridden per Workout.

## Follow
A one-way link from a **Follower** to the User they follow. Instant by default; if the followed User turns on **Approve Followers**, a Follow starts as a **Follow Request** that they accept or decline. A User can remove any Follower.

## Feed
The dashboard stream of Workouts from the Users you follow plus your own, newest Workout start time first, loaded as you scroll.

## Workout Card
The summary of one Workout shown in the Feed and in My Workouts: owner's name, start time, title, description and quick Metrics.

## Like
A signed-in User's single mark of approval on a Workout.

## Comment
A text reply by a User on a Workout.

## Block
A User's choice to cut off another User. Removes any Follow between them in both directions and stops the blocked User from seeing, liking or commenting on the blocker's Workouts or profile.

## Notification
An in-app message telling a User that someone followed them, sent a Follow Request, Liked or Commented on their Workout.

## Goal
Something a User is working toward, shown on their profile. Two kinds:
- **Measurable Goal**: a target for distance, duration or number of Workouts over a repeating period (week, month, year), optionally for one Activity Type. Progress is calculated from Workouts.
- **Freeform Goal**: a text aim such as "Run the Boston Marathon". Not tracked by the system; the owner marks it achieved.

## Other (Activity Type)
The catch-all Activity Type for any sport that is not Run, Swim or Ride.

## Stat
A summary figure or trend shown on a User's profile, calculated across their Workouts (for example distance overall, or pace over time). Users switch each Stat in the **Stat Catalog** on or off. Pace-based Stats are always per Activity Type, never blended across sports.
_Avoid_: "metric" for these; a Metric belongs to one Workout, a Stat spans many.
