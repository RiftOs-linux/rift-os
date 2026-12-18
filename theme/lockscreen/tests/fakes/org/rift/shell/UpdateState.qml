// Stand-in for org.rift.shell's UpdateState: it records what is asked and
// never runs rift-update.
pragma Singleton
import QtQuick

QtObject {
    property bool restartPending: false
    property bool armsWithoutPassword: false
    property var calls: []
    signal armFailed(string reason)
    signal armSucceeded()
    function updateAndRestart() { calls = calls.concat(["restart"]) }
    function updateAndShutdown() { calls = calls.concat(["shutdown"]) }
}
