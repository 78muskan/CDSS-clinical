
import {
  useAuthUser as usePalettePermissionUser
} from "../../security/AuthContext";

import {
  canAccessPortalPath
} from "../../security/portalPermissions";

import { useEffect } from "react";
import { useNavigate } from "react-router-dom";

import { Command } from "cmdk";
import * as Dialog from "@radix-ui/react-dialog";

import { navigation } from "../../lib/navigation";

export default function CommandPalette({
  open,
  setOpen
}: {
  open: boolean;
  setOpen: (value: boolean) => void;
}) {
  const navigate = useNavigate();

  const palettePermissionUser =
    usePalettePermissionUser();

  const permittedCommands =
    navigation.filter(item =>
      canAccessPortalPath(
        palettePermissionUser,
        item.path
      )
    );



  useEffect(() => {
    function handleKey(event: KeyboardEvent) {
      if (
        (event.ctrlKey || event.metaKey) &&
        event.key.toLowerCase() === "k"
      ) {
        event.preventDefault();
        setOpen(!open);
      }
    }

    window.addEventListener("keydown", handleKey);

    return () =>
      window.removeEventListener("keydown", handleKey);
  }, [open, setOpen]);

  return (
    <Dialog.Root open={open} onOpenChange={setOpen}>
      <Dialog.Portal>
        <Dialog.Overlay className="command-overlay" />

        <Dialog.Content className="command-content">
          <Dialog.Title className="sr-only">
            Workspace navigation
          </Dialog.Title>

          <Dialog.Description className="sr-only">
            Search and navigate available application pages.
          </Dialog.Description>

          <Command label="Workspace navigation">
            <Command.Input
              placeholder="Search workspace pages..."
            />

            <Command.List className="mt-3 max-h-80 overflow-auto">
              <Command.Empty>
                No matching page found.
              </Command.Empty>

              <Command.Group>
                {permittedCommands.map(item => (
                  <Command.Item
                    key={item.path}
                    value={item.label}
                    onSelect={() => {
                      navigate(item.path);
                      setOpen(false);
                    }}
                  >
                    <item.icon size={18} />
                    {item.label}
                  </Command.Item>
                ))}
              </Command.Group>
            </Command.List>
          </Command>

          <div className="border-t divider mt-3 pt-3
            text-xs muted flex justify-between">
            <span>Arrow keys to navigate</span>
            <span>Esc to close</span>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
