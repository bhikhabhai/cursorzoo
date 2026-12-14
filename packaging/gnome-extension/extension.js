// Wayland hides the pointer from X11 programs; tell cursorzoo-pet where it is,
// and (for the snake's eggs) how many left clicks there have been anywhere.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

const IFACE = `<node><interface name="org.cursorzoo.Pointer">
  <method name="Get"><arg type="i" direction="out"/><arg type="i" direction="out"/></method>
  <method name="Presses"><arg type="u" direction="out"/></method>
</interface></node>`;

export default class CursorZooPointer {
    enable() {
        this._presses = 0;
        this._down = false;
        this._watch = 0;
        this._asked = 0;
        this._obj = Gio.DBusExportedObject.wrapJSObject(IFACE, {
            Get: () => global.get_pointer().slice(0, 2),
            Presses: () => {
                // look at the button only while a snake keeps asking (each tick)
                this._asked = GLib.get_monotonic_time();
                if (!this._watch)
                    this._watch = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 20, () => this._look());
                return this._presses;
            },
        });
        this._obj.export(Gio.DBus.session, '/org/cursorzoo/Pointer');
        this._name = Gio.bus_own_name_on_connection(Gio.DBus.session,
            'org.cursorzoo.Pointer', Gio.BusNameOwnerFlags.NONE, null, null);
    }

    _look() {
        const down = (global.get_pointer()[2] & Clutter.ModifierType.BUTTON1_MASK) !== 0;
        if (down && !this._down)
            this._presses = (this._presses + 1) >>> 0;
        this._down = down;
        if (GLib.get_monotonic_time() - this._asked < 1000000)
            return GLib.SOURCE_CONTINUE;
        this._watch = 0;
        return GLib.SOURCE_REMOVE;
    }

    disable() {
        if (this._watch)
            GLib.source_remove(this._watch);
        this._watch = 0;
        Gio.bus_unown_name(this._name);
        this._obj.unexport();
        this._obj = null;
    }
}
