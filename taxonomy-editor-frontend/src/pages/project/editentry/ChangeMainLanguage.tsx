import { useState } from "react";
import {
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
} from "@mui/material";

type ChangeMainLanguageProps = {
  mainLanguage: string;
  languageName: string;
  onChange: () => void;
};

export function ChangeMainLanguage({
  mainLanguage,
  languageName,
  onChange,
}: ChangeMainLanguageProps) {
  const [open, setOpen] = useState(false);

  const handleClick = () => {
    if (mainLanguage === "xx" || mainLanguage === "en") {
      setOpen(true);
    } else {
      onChange();
    }
  };

  return (
    <>
      <Button size="small" onClick={handleClick}>
        Make main language
      </Button>
      <Dialog open={open} onClose={() => setOpen(false)}>
        <DialogTitle>Change main language to {languageName}?</DialogTitle>
        <DialogContent>
          <DialogContentText>
            English and fallback translations are preferred as the main
            language. Saving this change will also change the entry ID.
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)}>Cancel</Button>
          <Button onClick={onChange}>Change main language</Button>
        </DialogActions>
      </Dialog>
    </>
  );
}
