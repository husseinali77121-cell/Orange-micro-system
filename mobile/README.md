# Orange Micro Android app

A Capacitor shell that opens the deployed Streamlit app (the same approach as
Orange-mobile-Culture). Nothing in the phone app holds patient data: it is the
website in a native window, with an offline page (`www/index.html`) that
reconnects by itself.

Build: GitHub > Actions > "Build Android APK" > Run workflow, and type the app
address (https://<name>.streamlit.app). The APK appears under Releases > apk-latest.

The first build is signed with the shared debug key, which is fine for installing
on the lab's phones. A Google Play release needs your own signing key later.
