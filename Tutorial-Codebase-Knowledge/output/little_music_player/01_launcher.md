# Chapter 1: Launcher

Welcome to the tutorial for the `little-music-player` project! In this first chapter, we'll explore the `Launcher` component, the initial entry point for our application.

## What is the Launcher?

Think of the `Launcher` as the application's front door or lobby. When you tap the app icon, or when you share a music file to the app, the `Launcher` is the first thing that greets you. Its primary job is simple but crucial:

1.  **Receive the user's request:** This could be just opening the app normally, or it could be a specific request like "play this music file" or "play all music in this folder".
2.  **Delegate the heavy lifting:** The `Launcher` doesn't actually *play* the music itself. It's like a ticket booth – it takes your request and then passes you over to the main event, which in our case is the [Service](02_service.md).
3.  **Get out of the way:** Once the request is processed and the [Service](02_service.md) is started, the `Launcher` finishes itself and disappears. It doesn't need to stay open in the background.

This separation of concerns is important. The `Launcher` handles the initial interaction and setup, while the [Service](02_service.md) manages the ongoing playback, even when the app's visible UI is closed.

## Handling Different Entry Points

The `Launcher` needs to know *why* it was started. Was it a simple launch, or was it triggered by another app sharing a file? Android uses `Intents` to communicate these actions. The `Launcher` checks the `Intent` it receives to determine the user's request.

Let's look at the `onCreate` method in `Launcher.java`:

```java
// File: app\src\main\java\com\martinmimigames\littlemusicplayer\Launcher.java

@Override
protected void onCreate(Bundle savedInstanceState) {
    super.onCreate(savedInstanceState);
    setContentView(R.layout.activity_main);

    // Check the action of the incoming Intent
    if (!Intent.ACTION_VIEW.equals(getIntent().getAction())
            && !Intent.ACTION_SEND.equals(getIntent().getAction())
            && !Intent.ACTION_SEND_MULTIPLE.equals(getIntent().getAction())) {

        // If none of the above actions, it's likely a normal app launch
        /* set listener for button */
        findViewById(R.id.file_opener).setOnClickListener(v -> {
            /* request a file from the system */
            final Intent fileIntent = new Intent(Intent.ACTION_GET_CONTENT);
            fileIntent.setType("audio/*"); // Only show audio files
            startActivityForResult(fileIntent, Launcher.FILE_REQUEST_CODE);
        });

        // Code for folder opening button (visible on newer Android versions)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            findViewById(R.id.folder_opener).setVisibility(View.VISIBLE);
            findViewById(R.id.folder_opener).setOnClickListener(v -> {
                final Intent folderIntent = new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);
                startActivityForResult(folderIntent, Launcher.FOLDER_REQUEST_CODE);
            });
        }

        // Return here, as the rest of the logic is for handling incoming file/folder Intents
        return;
    }

    // If the Intent action *is* one of the file/folder actions, process it
    onIntent(getIntent());
}
```

This code first checks the `Intent` that started the activity.
*   If the action is `ACTION_VIEW` (opening a single file), `ACTION_SEND` (sharing a single item), or `ACTION_SEND_MULTIPLE` (sharing multiple items), it means the user is trying to open a file or files. The code then proceeds to call the `onIntent` method to handle this request.
*   If the action is *not* one of these (which happens during a normal app launch from the icon), the code sets up buttons in the layout (`activity_main.xml`) that allow the user to manually pick a file or a folder using the system's file picker interface. Tapping these buttons triggers new `Intents` to the system to open the picker.

## Picking Files or Folders

When the user taps the "Open File" or "Open Folder" buttons in the `Launcher`'s UI, the app starts another activity (the system's file picker) and waits for a result. The `onActivityResult` method handles what happens when the system picker returns a selection.

```java
// File: app\src\main\java\com\martinmimigames\littlemusicplayer\Launcher.java

@Override
protected void onActivityResult(int requestCode, int resultCode, Intent intent) {
    /* if result unusable, discard */
    if (resultCode != Activity.RESULT_OK) return;

    if (requestCode == Launcher.FILE_REQUEST_CODE) {
        /* redirect to service */
        // The system picker returned a single file URI in 'intent.getData()'
        // We package this into a new Intent with ACTION_VIEW and start Launcher again
        intent.setClass(this, Launcher.class); // Target Launcher activity
        intent.setAction(Intent.ACTION_VIEW); // Action for viewing a single item
        // The URI is already in intent.getData()
        startActivity(intent); // This will trigger onNewIntent(intent)

    } else if (requestCode == Launcher.FOLDER_REQUEST_CODE && Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
        // The system picker returned a folder URI in 'intent.getData()'
        ArrayList<Uri> audioList;
        // Code to read all audio files within the selected folder...
        // ... (This part is complex and involves ContentResolver/DocumentsContract,
        //      we'll skip the details for this chapter) ...
        try {
            // Assume audioList is populated with URIs from the folder
             audioList = new ArrayList<>(); // Simplified
             // Example: audioList.add(uri1); audioList.add(uri2);

             // Package the list of URIs into a new Intent with ACTION_SEND_MULTIPLE
             intent.setClass(this, Launcher.class); // Target Launcher activity
             intent.setAction(Intent.ACTION_SEND_MULTIPLE); // Action for multiple items
             intent.putParcelableArrayListExtra(Intent.EXTRA_STREAM, audioList);
             startActivity(intent); // This will trigger onNewIntent(intent)
        } catch (Exception e) {
             // Handle potential errors during folder traversal
        }
    }
}
```

When the user picks a file (`FILE_REQUEST_CODE`), the result `Intent` contains the `Uri` of the selected file. The `Launcher` then creates *a new `Intent`*, sets its action to `ACTION_VIEW`, puts the file `Uri` in it, and starts *itself* again with this new `Intent`. This is a clever way to reuse the existing logic for handling incoming file `Intents`.

Similarly, when a folder is picked (`FOLDER_REQUEST_CODE`), the code reads all audio files within that folder (the detailed implementation is a bit complex and not essential for understanding the `Launcher`'s core role, so we've simplified it here). It collects the `Uri`s of these files into a list and then creates a new `Intent` with `ACTION_SEND_MULTIPLE`, puts the list of `Uri`s in an extra, and starts *itself* again.

Starting itself with a new `Intent` triggers the `onNewIntent` method, which simply calls `onIntent`.

## Delegating to the Service and Finishing

Whether the `Launcher` was started by an external `Intent` (like sharing a file) or by the user picking a file/folder from the UI (which then generates a new `Intent` internally), the final step is always the same: delegate the request to the [Service](02_service.md) and finish. This logic is encapsulated in the `onIntent` method:

```java
// File: app\src\main\java\com\martinmimigames\littlemusicplayer\Launcher.java

/**
 * restarts service
 */
private void onIntent(Intent intent) {
    // 1. Set the target component of the Intent to the Service class
    intent.setClass(this, Service.class);

    // 2. Stop any existing Service instance (ensures a clean start for the new playlist)
    stopService(intent);

    // 3. Start the Service with the Intent containing the file/folder URI(s)
    startService(intent);

    /* does not need to keep this activity */
    // 4. Finish the Launcher activity so it closes
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP)
        finishAndRemoveTask(); // Nicer way to finish on newer APIs
    else
        finish();
}
```

This method is the heart of the `Launcher`'s delegation role.
1.  It takes the incoming `Intent` (which now contains the `Uri` or `Uri`s of the audio file(s) or folder).
2.  It changes the `Intent`'s target to be the `Service.class`.
3.  It calls `stopService` and then `startService` with this modified `Intent`. Stopping the service first ensures that if the user opens new files while music is already playing, the current playback is stopped and a new playlist is generated from the newly opened files.
4.  Finally, it calls `finish()` (or `finishAndRemoveTask()` on newer Android versions) to close the `Launcher` activity. Its job is done; the [Service](02_service.md) is now responsible for playback.

## The Flow of Control

Here's a simple sequence diagram illustrating how the `Launcher` handles opening a file via sharing:

```mermaid
sequenceDiagram
    participant User
    participant OS as Android OS
    participant Launcher as Launcher Activity
    participant Service as Music Service

    User->>OS: Share music file
    OS->>Launcher: Start Activity (Intent: ACTION_VIEW, Data: file://...)
    Launcher->>Launcher: Check Intent action
    Launcher->>Launcher: Call onIntent(intent)
    Launcher->>Service: stopService(intent)
    Launcher->>Service: startService(intent)
    Launcher->>OS: finish()
    OS->>User: Launcher activity closes
    Service->>Service: Start playback (handled in Service.onStartCommand)
```

This diagram shows how the `Launcher` acts as a brief intermediary, receiving the initial request and immediately passing it off to the [Service](02_service.md) before closing itself.

## Conclusion

The `Launcher` is the essential gateway to the `little-music-player`. It serves as the initial point of interaction, handling both normal app launches (by providing UI to select files/folders) and requests to play specific files or folders received from other apps via `Intents`. Its core responsibility is to extract the user's request (the audio file/folder `Uri`s) and pass this information to the background [Service](02_service.md) which will then manage the actual playback. Once the [Service](02_service.md) is started, the `Launcher` gracefully exits.

In the next chapter, we will dive into the [Service](02_service.md) and understand how it receives the information from the `Launcher` and starts the music playback in the background.

[Next Chapter: Service](02_service.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)