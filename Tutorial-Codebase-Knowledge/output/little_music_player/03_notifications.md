# Chapter 3: Notifications

Welcome back to the `little-music-player` tutorial! In the previous chapter, [Chapter 2: Service](02_service.md), we learned how the `Service` component runs in the background, managing the music playback and becoming a foreground service.

While the `Service` handles the playback itself, users need a way to control the music without opening the main app. This is where the `Notifications` component comes in.

## What are Notifications (in this context)?

Think of the `Notifications` component as the "mini remote control" that lives in your phone's notification area and on the lock screen. When music is playing, this component creates and manages a persistent notification that:

1.  **Displays Information:** Shows the title of the currently playing song.
2.  **Provides Controls:** Offers buttons like Play/Pause, Skip, Loop, and Close.
3.  **Sends Commands:** When you tap one of these buttons, the notification sends a command back to the [Service](02_service.md), telling it what to do (pause, skip, etc.).

This allows users to easily interact with the music player regardless of whether the app's main window is visible or not.

## Why a Persistent Notification?

As discussed in [Chapter 2: Service](02_service.md), music playback is a background task the user is actively aware of. Android requires that a `Service` performing such a task (a "Foreground Service") must display a persistent notification. This notification serves two main purposes:

*   **User Awareness:** It informs the user that a background process is running and consuming resources (like battery and CPU).
*   **System Management:** It tells the Android system that this service is important and should not be killed easily when the system needs memory.

Our `Notifications` component is responsible for creating and managing this required foreground notification, making it functional by adding playback controls.

## How Notifications Send Commands

A key concept here is how tapping a button on the notification triggers an action in our background [Service](02_service.md). Notifications themselves can't directly call methods in your Service. Instead, they use `PendingIntent`s.

A `PendingIntent` is like a token that you give to another application (in this case, the Android system's notification manager) allowing it to perform an action on your application's behalf *later*. When the user taps a button on the notification, the system "fires" the `PendingIntent` associated with that button.

In our `little-music-player`, the `PendingIntent`s are configured to `startService` again, but this time, the `Intent` they send includes a special "extra" piece of data (a byte) that tells the [Service](02_service.md) *which* command was requested (Play/Pause, Skip, etc.). The [Service](02_service.md)'s `onStartCommand` method (which we saw in [Chapter 2: Service](02_service.md)) receives this `Intent`, checks the command extra, and performs the requested action.

## Using the Notifications Component (from Service's View)

The [Service](02_service.md) is the main user of the `Notifications` component. It interacts with it at several key moments:

1.  **Initialization:** When the Service is created, it initializes the `Notifications` component and sets up the notification channel (required on newer Android versions).

    ```java
    // File: app\src\main\java\com\martinmimigames\littlemusicplayer\Service.java
    public Service() {
        hwListener = new HWListener(this);
        notifications = new Notifications(this); // Initialize Notifications
        playlist = new Playlist(this);
    }

    @Override
    public void onCreate() {
        hwListener.create();
        notifications.create(); // Call create() on Notifications

        super.onCreate();
    }
    ```

    The `notifications.create()` call handles setting up the necessary notification channel for Android 8.0 (Oreo) and above.

2.  **Starting Playback:** When the Service starts playing a new track (in `playEntryFromPlaylist()`), it tells the `Notifications` component to display the notification for this track.

    ```java
    // File: app\src\main\java\com\martinmimigames\littlemusicplayer\Service.java
    private void playEntryFromPlaylist() {
        // ... (get entry, setup audioPlayer) ...

        /* create notification for playback control */
        // Tell Notifications to get the notification for the current track
        notifications.getNotification(entry.title, entry.canLoop, iterator.hasNext());

        /* start service as foreground */
        // Use the notification object provided by the Notifications component
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q)
            startForeground(Notifications.NOTIFICATION_ID, notifications.notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
        else // For older Android versions
            startForeground(Notifications.NOTIFICATION_ID, notifications.notification);

        // ... (error handling) ...
    }
    ```

    The `notifications.getNotification()` method is called with the track title and boolean flags indicating if the track can be looped and if there are more tracks (to determine if the skip button should be enabled). After this call, the `notifications.notification` field holds the `Notification` object needed for `startForeground()`.

3.  **Changing Playback State:** When the Service's playback state changes (e.g., user taps Play/Pause, or the Service loops a track), it updates the notification text to reflect the new state.

    ```java
    // File: app\src\main\java\com\martinmimigames\littlemusicplayer\Service.java
    @Override
    public void setState(boolean playing, boolean looping) {
        audioPlayer.setState(playing, looping);
        hwListener.setState(playing, looping);
        notifications.setState(playing, looping); // Tell Notifications the new state
    }
    ```

    The `notifications.setState()` method is called with the current playing and looping status.

4.  **Playback Resets/Stops:** When the Service moves to the next track or stops playback entirely, it tells the `Notifications` component to remove the current notification.

    ```java
    // File: app\src\main\java\com\martinmimigames\littlemusicplayer\Service.java
    @Override
    public void onMediaPlayerReset() {
        notifications.onMediaPlayerReset(); // Tell Notifications to remove itself
        hwListener.onMediaPlayerReset();
        if (audioPlayer != null)
            audioPlayer.onMediaPlayerReset();
    }

    @Override
    public void onDestroy() {
        onMediaPlayerReset(); // This calls notifications.onMediaPlayerReset()
        notifications.onMediaPlayerDestroy(); // Additional cleanup if needed
        // ... (other cleanup) ...
        super.onDestroy();
    }
    ```

    The `notifications.onMediaPlayerReset()` method is called to dismiss the notification.

## Inside the Notifications Component

Let's look at the `Notifications.java` file to understand how it works internally.

First, the constructor takes the `Service` instance, which is needed to create `PendingIntent`s.

```java
// File: app\src\main\java\com\martinmimigames\littlemusicplayer\Notifications.java
class Notifications implements MediaPlayerStateListener {
  // ... constants and fields ...
  private final Service service;
  // ... notification objects ...

  public Notifications(Service service) {
    this.service = service; // Store the Service instance
  }
  // ... methods ...
}
```

The `create()` method handles the notification channel setup for modern Android versions.

```java
// File: app\src\main\java\com\martinmimigames\littlemusicplayer\Notifications.java
public void create() {
  if (Build.VERSION.SDK_INT >= 26) {
    /* create a notification channel */
    var name = "Playback Control";
    var description = "Notification audio controls";
    var importance = NotificationManager.IMPORTANCE_LOW; // LOW importance means no sound/vibration
    var notificationChannel = NotificationHelper.setupNotificationChannel(service, NOTIFICATION_CHANNEL, name, description, importance);
    notificationChannel.setSound(null, null);
    notificationChannel.setVibrationPattern(null);
  }
}
```

The core logic for generating the notification happens in `getNotification()`.

```java
// File: app\src\main\java\com\martinmimigames\littlemusicplayer\Notifications.java
/**
 * create and start playback control notification
 */
void getNotification(final String title, boolean canLoop, boolean canSkip) {

  /* calls for control logic by starting activity with flags */
  // Generate PendingIntents for each action, passing a command byte
  var killIntent = genIntent(1, Launcher.KILL);
  var playPauseIntent = genIntent(2, Launcher.PLAY_PAUSE);
  var loopIntent = genIntent(3, Launcher.LOOP);
  var skipIntent = genIntent(4, Launcher.SKIP);

  // Setup the notification builder with title, intents, and action buttons
  setupNotificationBuilder(title, playPauseIntent, killIntent, loopIntent, skipIntent, canLoop, canSkip);

  // Build the actual Notification object
  genNotification(); // Calls buildNotification() internally

  // Setup for older API levels if needed (uses RemoteViews)
  setupNotification(title, killIntent);

  // Publish the notification to the system
  update();
}
```

This method orchestrates the creation process. It first generates the `PendingIntent`s for each control action using the `genIntent` helper method.

```java
// File: app\src\main\java\com\martinmimigames\littlemusicplayer\Notifications.java
/**
 * Generate pending intents for service control
 *
 * @param id     the id for the intent (unique request code)
 * @param action the control action (a byte from Launcher.java)
 * @return the pending intent generated
 */
PendingIntent genIntent(int id, byte action) {
  /* flags for control logics on notification */
  var pendingIntentFlag = PendingIntent.FLAG_IMMUTABLE; // Required for modern Android
  if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.CUPCAKE)
    pendingIntentFlag |= PendingIntent.FLAG_UPDATE_CURRENT; // Keep extra data updated

  var intentFlag = Intent.FLAG_ACTIVITY_NO_HISTORY; // Don't add to activity history
  if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.ECLAIR)
    intentFlag |= Intent.FLAG_ACTIVITY_NO_ANIMATION; // No animation when starting service

  return PendingIntent
    .getService(service, id, new Intent(service, Service.class) // Target the Service class
        .addFlags(intentFlag)
        .putExtra(Launcher.TYPE, action) // Add the command byte as an extra
      , pendingIntentFlag);
}
```

The `genIntent` method creates an `Intent` targeting the `Service.class`. It adds an extra named `Launcher.TYPE` containing a byte value that represents the desired action (e.g., `Launcher.PLAY_PAUSE`, `Launcher.KILL`). It then wraps this `Intent` in a `PendingIntent.getService()`, which means when this `PendingIntent` is fired, it will call `onStartCommand` on our `Service`.

The `setupNotificationBuilder` configures the standard aspects of the notification.

```java
// File: app\src\main\java\com\martinmimigames\littlemusicplayer\Notifications.java
/**
 * setup notification properties using Notification.Builder
 * (Used for API 11+)
 */
void setupNotificationBuilder(String title, PendingIntent playPauseIntent, PendingIntent killIntent, PendingIntent loopIntent, PendingIntent skipIntent, boolean allowLoop, boolean canSkip) {
  if (Build.VERSION.SDK_INT < 11) return; // Builder is for API 11+

  // create builder instance (using channel ID for API 26+)
  if (Build.VERSION.SDK_INT >= 26) {
    builder = new Notification.Builder(service, NOTIFICATION_CHANNEL);
  } else {
    builder = new Notification.Builder(service);
  }

  if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
    builder.setCategory(Notification.CATEGORY_SERVICE); // Hint to system it's a service notification
  }

  builder.setSmallIcon(R.drawable.ic_notif); // Required icon
  builder.setContentTitle(title); // Song title
  builder.setSound(null); // No notification sound
  builder.setVibrate(null); // No vibration
  // Actions/Buttons are added differently based on API level
  if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.JELLY_BEAN) { // API 16+
    builder.setContentText("buffering"); // Initial text
    builder.setContentIntent(playPauseIntent); // Default tap action (play/pause the current song)
    if (allowLoop)
      builder.addAction(0, "loop", loopIntent); // Add Loop button
    if (canSkip)
      builder.addAction(0, "skip", skipIntent); // Add Skip button
    builder.addAction(0, TAP_TO_CLOSE, killIntent); // Add Close button
  } else { // API 11-15 (basic notification)
    builder.setContentText(TAP_TO_CLOSE);
    builder.setContentIntent(killIntent); // Only Close action on tap
  }
}
```

This method sets the icon, title, and basic appearance. It also attaches the generated `PendingIntent`s to the notification. For newer Android versions (API 16+), it adds dedicated action buttons for loop, skip, and kill, and the main tap action triggers play/pause. For older versions, the main tap action is the only control, typically configured to stop the service.

The `setState` method is called by the Service whenever the playback state changes. It updates the notification's content text to reflect the current state (Playing/Paused, Looping).

```java
// File: app\src\main\java\com\martinmimigames\littlemusicplayer\Notifications.java
@Override
public void setState(boolean playing, boolean looping) {
  // no notification controls < Jelly bean (API 16)
  if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.JELLY_BEAN) {
    var playbackText = "Tap to ";
    playbackText += (playing) ? "pause" : "play";
    if (looping) {
      playbackText += " | looping";
    }
    builder.setContentText(playbackText); // Update the content text
    buildNotification(); // Rebuild the notification object
    update(); // Publish the update
  }
}
```

Finally, `onMediaPlayerReset` is called when the Service finishes playback or moves to a new track. It removes the notification from the system's notification bar.

```java
// File: app\src\main\java\com\martinmimigames\littlemusicplayer\Notifications.java
@Override
public void onMediaPlayerReset() {
  /* remove notification from stack */
  NotificationHelper.unsend(service, NOTIFICATION_ID); // Dismiss the notification
}

@Override
public void onMediaPlayerDestroy() {
  // This might be called during service shutdown, but onMediaPlayerReset
  // is typically sufficient to remove the notification.
}
```

## Flow of Notifications and Commands

Here's how the Notifications component fits into the flow when the Service starts playing and a user interacts with the notification:

```mermaid
sequenceDiagram
    participant Service as Music Service
    participant Notifications as Notifications Component
    participant OS as Android OS
    participant User as User

    Service->>Notifications: getNotification(title, loop, skip)
    Notifications->>Notifications: genIntent(KILL)
    Notifications->>Notifications: genIntent(PLAY_PAUSE)
    Notifications->>Notifications: genIntent(LOOP)
    Notifications->>Notifications: genIntent(SKIP)
    Notifications->>Notifications: setupNotificationBuilder(...)
    Notifications->>Notifications: buildNotification()
    Notifications->>OS: startForeground(ID, notification) / update()
    OS->>User: Display Notification with buttons

    User->>OS: Tap Play/Pause button
    OS->>OS: Fire PendingIntent for PLAY_PAUSE
    OS->>Service: onStartCommand(Intent with EXTRA_TYPE=PLAY_PAUSE)
    Service->>Service: Handle PLAY_PAUSE command
    Service->>Service: setState(new_playing_state, looping_state)
    Service->>Notifications: setState(new_playing_state, looping_state)
    Notifications->>Notifications: update()
    Notifications->>OS: Update Notification
    OS->>User: Update Notification UI (e.g., text changes)

    User->>OS: Tap Close button
    OS->>OS: Fire PendingIntent for KILL
    OS->>Service: onStartCommand(Intent with EXTRA_TYPE=KILL)
    Service->>Service: Handle KILL command (call stopSelf())
    Service->>OS: stopSelf()
    OS->>Service: onDestroy()
    Service->>Notifications: onMediaPlayerReset()
    Notifications->>OS: unsend(ID)
    OS->>User: Dismiss Notification
```

This diagram shows the Service asking Notifications to create and display the notification, the user interacting with it, and the system using the `PendingIntent` to send a command back to the Service's `onStartCommand` method.

## Conclusion

The `Notifications` component provides the essential user interface for controlling the `little-music-player` when the main app window is not active. It creates and manages the persistent notification required for the foreground [Service](02_service.md), displaying track information and providing interactive buttons. These buttons function by sending specific command `Intent`s back to the [Service](02_service.md) via `PendingIntent`s, allowing the Service to respond to user input from the notification area.

In the next chapter, we will explore another way the user can control playback in the background: the [HWListener](04_hwlistener.md), which handles commands from hardware buttons like those on headphones.

[Next Chapter: HWListener](04_hwlistener.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)