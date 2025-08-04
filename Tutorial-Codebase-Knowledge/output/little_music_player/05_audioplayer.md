# Chapter 5: AudioPlayer

Welcome back to the `little-music-player` tutorial! In the previous chapter, [Chapter 4: HWListener](04_hwlistener.md), we explored how the application listens for and responds to hardware media button presses. We've covered how the [Launcher](01_launcher.md) starts the [Service](02_service.md), how the [Service](02_service.md) runs in the background and uses [Notifications](03_notifications.md) and [HWListener](04_hwlistener.md) for controls.

Now, it's time to get to the core task: actually playing the audio. This is the job of the `AudioPlayer` component.

## What is the AudioPlayer?

Imagine our music player as an orchestra. The [Service](02_service.md) is the conductor, managing the flow of the music and telling everyone what to do. The [Notifications](03_notifications.md) and [HWListener](04_hwlistener.md) are like cues from the audience or external signals. The `AudioPlayer` is the actual instrument player – it takes a specific piece of music (an audio file) and produces the sound.

Specifically, the `AudioPlayer` component in our project is a wrapper around Android's built-in `MediaPlayer` class. Its primary responsibilities are:

1.  **Loading Audio:** Taking the location of an audio file (provided as a `Uri`) and loading it into the `MediaPlayer`.
2.  **Initiating Playback:** Starting the process of decoding and playing the audio.
3.  **Managing State:** Responding to commands to play, pause, or loop the audio.
4.  **Reporting Completion:** Notifying the [Service](02_service.md) when a track has finished playing.
5.  **Cleanup:** Properly releasing the underlying `MediaPlayer` resources when playback stops or the service is destroyed.

The `AudioPlayer` isolates the low-level details of using `MediaPlayer` from the rest of the application logic in the [Service](02_service.md).

## The Core Use Case: Playing a Single Track

The main job of the `AudioPlayer` is straightforward: given a `Uri` pointing to an audio file, play it. The [Service](02_service.md) is the component that tells the `AudioPlayer` to do this, typically after selecting a track from the [Playlist](06_playlist.md).

Let's look at how the [Service](02_service.md) initiates playback using the `AudioPlayer` in the `playEntryFromPlaylist()` method:

```java
// File: app\src\main\java\com\martinmimigames\littlemusicplayer\Service.java

private void playEntryFromPlaylist() {
    var entry = iterator.next(); // Get the next track's info

    // ... (handle http/https logic - omitted for clarity) ...

    try {
        /* get audio playback logic and start async */
        // 1. Create a new AudioPlayer instance with the track's Uri
        audioPlayer = new AudioPlayer(this, entry.location);
        // 2. Start the AudioPlayer (this begins preparing and playing)
        audioPlayer.start();

        /* create notification for playback control */
        // ... (tell notifications - omitted) ...

        /* start service as foreground */
        // ... (start foreground - omitted) ...

    } catch (Exception e) { // Catch potential errors during setup
        // ... (error handling) ...
    }
}
```

In this snippet, when the [Service](02_service.md) decides to play a new track, it creates a new instance of `AudioPlayer`, passing its own context (`this`) and the `Uri` of the audio file (`entry.location`). It then calls `audioPlayer.start()`. This `start()` method, because `AudioPlayer` extends `Thread`, actually begins the execution of the `run()` method in a separate thread, which is where the `MediaPlayer` preparation happens.

## How AudioPlayer Works Internally

The `AudioPlayer` class wraps a `MediaPlayer` object. Playing audio involves several steps:

1.  **Instantiation:** Create a `MediaPlayer` instance.
2.  **Set Data Source:** Tell the `MediaPlayer` *what* to play by providing the `Uri`.
3.  **Prepare:** This is a potentially time-consuming step where the `MediaPlayer` loads the file, decodes its metadata, and gets ready for playback. For local files, this is fast; for network streams, it can take time. It's best done *asynchronously* to avoid blocking the main application thread.
4.  **Start:** Begin playback.
5.  **Playback:** The `MediaPlayer` handles the decoding and outputting of audio.
6.  **Completion:** When the track finishes, the `MediaPlayer` signals completion.
7.  **Cleanup:** Release the `MediaPlayer` resources when done.

Our `AudioPlayer` manages these steps. Let's look at key parts of its implementation:

```java
// File: app\src\main\java\com\martinmimigames\littlemusicplayer\AudioPlayer.java

class AudioPlayer extends Thread implements MediaPlayer.OnCompletionListener, MediaPlayerStateListener {

  private final Service service;
  private final MediaPlayer mediaPlayer;

  public AudioPlayer(Service service, Uri location) throws IllegalArgumentException, IllegalStateException, SecurityException, IOException {
    this.service = service;
    /* initiate new audio player */
    mediaPlayer = new MediaPlayer(); // 1. Instantiate MediaPlayer

    /* setup player variables */
    // 2. Set Data Source
    mediaPlayer.setDataSource(service, location);

    // Configure audio attributes (handles different Android versions)
    if (Build.VERSION.SDK_INT < Build.VERSION_CODES.LOLLIPOP) {
      mediaPlayer.setAudioStreamType(AudioManager.STREAM_MUSIC);
    } else {
      mediaPlayer.setAudioAttributes(
        new AudioAttributes.Builder()
          .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
          .setUsage(AudioAttributes.USAGE_MEDIA)
          .build()
      );
    }

    mediaPlayer.setLooping(false); // Default to not looping

    /* setup listeners for further logics */
    // 6. Setup Completion Listener
    mediaPlayer.setOnCompletionListener(this);
  }

  // ... other methods ...
}
```

The constructor creates the `MediaPlayer`, sets its data source using the provided `Uri`, configures audio attributes, and importantly, sets `this` (`AudioPlayer` itself) as the `OnCompletionListener` for the `MediaPlayer`.

The `start()` method inherited from `Thread` causes the `run()` method to execute:

```java
// File: app\src\main\java\com\martinmimigames\littlemusicplayer\AudioPlayer.java

@Override
public void run() {
  /* get ready for playback */
  try {
    // 3. Prepare the MediaPlayer (synchronously in this thread)
    mediaPlayer.prepare();
    // 4. Start playback
    mediaPlayer.start();
    // Notify the Service that playback has started
    service.setState(true, false);
  } catch (IllegalStateException e) {
    // Handle errors during prepare/start
    Exceptions.throwError(service, Exceptions.IllegalState);
    service.playOrDestroy(); // Tell Service to handle the error (try next track or stop)
  } catch (IOException e) {
    // Handle errors like file not found
    Exceptions.throwError(service, Exceptions.IO);
    service.playOrDestroy(); // Tell Service to handle the error
  }
}
```

The `run()` method performs the `prepare()` call. Since this happens in a separate thread created by `AudioPlayer` extending `Thread`, it doesn't block the main Service thread. Once prepared, it immediately calls `mediaPlayer.start()` to begin playback and then notifies the [Service](02_service.md) of the new state (`playing = true`). Error handling is included to catch issues during preparation or starting and delegate the problem back to the [Service](02_service.md) using `service.playOrDestroy()`.

When the `MediaPlayer` finishes playing the track, the `onCompletion` callback is triggered:

```java
// File: app\src\main\java\com\martinmimigames\littlemusicplayer\AudioPlayer.java

/**
 * notifies playback completion
 */
@Override
public void onCompletion(MediaPlayer mp) {
  // 6. Report Completion back to the Service
  service.onMediaPlayerComplete();
}
```

This method, required by the `MediaPlayer.OnCompletionListener` interface, is called by the `MediaPlayer` when playback reaches the end of the media source. The `AudioPlayer` simply delegates this notification to the [Service](02_service.md) by calling `service.onMediaPlayerComplete()`. The Service then decides whether to play the next track or stop.

The `AudioPlayer` also implements `MediaPlayerStateListener`, allowing the [Service](02_service.md) to control playback:

```java
// File: app\src\main\java\com\martinmimigames\littlemusicplayer\AudioPlayer.java

@Override
public void setState(boolean playing, boolean looping) {
  // 5. Manage State (Play/Pause/Loop)
  if (playing) {
    mediaPlayer.start(); // Start playback
  } else {
    mediaPlayer.pause(); // Pause playback
  }
  mediaPlayer.setLooping(looping); // Set looping state
}
```

The `setState` method is called by the [Service](02_service.md) (e.g., in response to a notification or hardware button command). It directly calls the corresponding methods on the internal `mediaPlayer` instance.

Finally, proper cleanup is essential. The `onMediaPlayerReset` and `interrupt` methods handle releasing the `MediaPlayer` resources:

```java
// File: app\src\main\java\com\martinmimigames\littlemusicplayer\AudioPlayer.java

@Override
public void onMediaPlayerReset() {
  // Reset the MediaPlayer to its uninitialized state
  mediaPlayer.reset();
}

@Override
public void onMediaPlayerDestroy() {
  /* interrupt audio playback logic */
  // This might be called when the Service is stopping
  if (!isInterrupted()) {
    interrupt(); // Call the interrupt method to release resources
  }
}

/**
 * release and kill service
 */
@Override
public void interrupt() {
  // 7. Cleanup: Release the MediaPlayer resources
  mediaPlayer.release();
  super.interrupt(); // Call the parent Thread's interrupt method
}
```

`onMediaPlayerReset` is called by the [Service](02_service.md) when moving to the next track. `interrupt` (called by `onMediaPlayerDestroy`) is used when the Service is stopping completely. Both ensure `mediaPlayer.release()` is called, which frees up system resources held by the `MediaPlayer`.

## Flow of Audio Playback

Here's a simplified sequence diagram showing the interaction between the Service, AudioPlayer, and the underlying MediaPlayer when a track starts and finishes:

```mermaid
sequenceDiagram
    participant Service as Music Service
    participant AudioPlayer as AudioPlayer Component
    participant MediaPlayer as Android MediaPlayer

    Service->>AudioPlayer: New AudioPlayer(context, uri)
    AudioPlayer->>MediaPlayer: new MediaPlayer()
    AudioPlayer->>MediaPlayer: setDataSource(uri)
    AudioPlayer->>MediaPlayer: setAudioAttributes(...)
    AudioPlayer->>MediaPlayer: setOnCompletionListener(this)
    Service->>AudioPlayer: start() (starts AudioPlayer thread)
    AudioPlayer->>MediaPlayer: prepare() (in background thread)
    MediaPlayer-->>AudioPlayer: (Preparation complete)
    AudioPlayer->>MediaPlayer: start()
    AudioPlayer->>Service: setState(true, false) (Playback started)

    Note over MediaPlayer: Audio is playing...

    MediaPlayer-->>AudioPlayer: onCompletion(mp) (Track finished)
    AudioPlayer->>Service: onMediaPlayerComplete()
    Service->>Service: Decide next action (play next or stop)
    Service->>AudioPlayer: onMediaPlayerReset() or onMediaPlayerDestroy()
    AudioPlayer->>MediaPlayer: reset() or release()
```

This diagram illustrates how the Service initiates the process, the AudioPlayer manages the MediaPlayer asynchronously, and how completion events are reported back up the chain.

## Conclusion

The `AudioPlayer` component is the vital link that connects our application logic to the Android system's audio playback capabilities. By wrapping the `MediaPlayer`, it provides a clean interface for the [Service](02_service.md) to load, play, control, and clean up audio playback for a single track. It handles the necessary asynchronous preparation and reports completion events back to the Service, allowing the Service to manage the overall playlist flow.

With the `AudioPlayer` explained, we now understand how individual songs are played. In the next chapter, we will look at the [Playlist](06_playlist.md) component, which is responsible for managing the sequence of tracks to be played.

[Next Chapter: Playlist](06_playlist.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)