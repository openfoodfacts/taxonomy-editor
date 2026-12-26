import useFetch from "@/components/useFetch";
import {
  Typography,
  TextField,
  Stack,
  Button,
  IconButton,
  Box,
  Alert,
} from "@mui/material";
import { Link } from "react-router-dom";
import { useEffect, useState } from "react";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogContentText from "@mui/material/DialogContentText";
import DialogTitle from "@mui/material/DialogTitle";
import AddBoxIcon from "@mui/icons-material/esm/AddBox";
import DeleteOutlineIcon from "@mui/icons-material/esm/DeleteOutline";
import CircularProgress from "@mui/material/CircularProgress";
import ISO6391 from "iso-639-1";
import { ENTER_KEYCODE } from "@/constants";
import { greyHexCode } from "@/constants";
import equal from "fast-deep-equal";

const ListEntryChildren = ({
  url,
  urlPrefix,
  updateChildren,
  setUpdateNodeChildren,
  previousUpdateChildren,
  setPreviousUpdateChildren,
  hasChanges,
  isSaving,
}) => {
  const [newChild, setNewChild] = useState("");
  const [newLanguageCode, setNewLanguageCode] = useState("");
  const [openDialog, setOpenDialog] = useState(false); // Used for Dialog component
  const isValidLanguageCode = ISO6391.validate(newLanguageCode); // Used for validating a new LC

  /* eslint no-unused-vars: ["error", { varsIgnorePattern: "^__" }] */
  const {
    data: incomingData,
    isPending,
    isError,
    errorMessage,
  } = useFetch<[string][]>(url);

  useEffect(() => {
    if (incomingData) {
      const ids = incomingData.map(([id]) => id);
      setUpdateNodeChildren(ids);
      setPreviousUpdateChildren(ids);
    }
  }, [incomingData, setPreviousUpdateChildren, setUpdateNodeChildren]);

  // Helper functions for Dialog component
  const handleCloseDialog = () => {
    setOpenDialog(false);
  };
  const handleOpenDialog = () => {
    setOpenDialog(true);
  };

  const handleAddChild = () => {
    const newChildID = newLanguageCode + ":" + newChild; // Reconstructing node ID
    setUpdateNodeChildren((prevState) => [...prevState, newChildID]);
    setOpenDialog(false);
  };

  const handleDeleteChild = (index) => {
    setUpdateNodeChildren(updateChildren.filter((_, i) => i !== index));
  };

  // Check error in fetch
  if (isError) {
    return (
      <Typography sx={{ ml: 4 }} variant="h5">
        {errorMessage}
      </Typography>
    );
  }

  if (isPending && !incomingData) {
    return (
      <Box sx={{ textAlign: "center", my: 5 }}>
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box>
      <Stack direction="row" alignItems="center">
        <Typography sx={{ ml: 4 }} variant="h5">
          {!updateChildren?.length ? "No children" : "Children"}
        </Typography>
        {!incomingData && (
          <Box sx={{ textAlign: "left", m: 3 }}>
            <CircularProgress size={20} />
          </Box>
        )}
        <IconButton
          sx={{ ml: 1, color: greyHexCode }}
          onClick={handleOpenDialog}
          disabled={isSaving}
        >
          <AddBoxIcon />
        </IconButton>
      </Stack>

      {/* Renders warning message to save changes to be able to click on a child node */}
      {(!equal(updateChildren, previousUpdateChildren) || hasChanges) && (
        <Alert severity="warning" sx={{ mb: 1, ml: 4, width: "fit-content" }}>
          {!equal(updateChildren, previousUpdateChildren) &&
            "You've just created a new child. To navigate to it, please ensure your changes are saved first."}
          {!equal(updateChildren, previousUpdateChildren) && <br />}
          {hasChanges &&
            "Changes are pending and have not been saved. Please save your changes before navigating to any child node. If you prefer not to save your pending changes but wish to avoid losing them, you can navigate to a child node in a new window."}
        </Alert>
      )}

      {/* Renders parents or children of the node */}
      <Stack direction="row" flexWrap="wrap">
        {updateChildren?.map((child, index) => (
          <Stack key={`${child}-${index}`} direction="row" alignItems="center">
            <Link
              to={
                // Is this a newly created child node that hasn't been saved yet?
                !previousUpdateChildren.includes(child)
                  ? "#"
                  : `${urlPrefix}/entry/${child}`
              }
              style={{ color: "#0064c8", display: "inline-block" }}
            >
              <Typography sx={{ ml: 8 }} variant="h6">
                {child}
              </Typography>
            </Link>
            <IconButton
              sx={{ ml: 1, color: greyHexCode }}
              onClick={() => handleDeleteChild(index)}
              disabled={isSaving}
            >
              <DeleteOutlineIcon />
            </IconButton>
          </Stack>
        ))}
      </Stack>

      {/* Dialog box for adding translations */}
      <Dialog open={openDialog} onClose={handleCloseDialog}>
        <DialogTitle>Add a child</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Enter the language code and the main name for the children
          </DialogContentText>
          <DialogContentText>Example - en:yogurts</DialogContentText>
          <Stack sx={{ mt: 2 }} direction="row" alignItems="center">
            <TextField
              onKeyPress={(e) => {
                e.keyCode === ENTER_KEYCODE && handleAddChild();
              }}
              onChange={(e) => {
                setNewLanguageCode(e.target.value);
              }}
              label="Language Code"
              error={!isValidLanguageCode}
              sx={{ width: 250, marginRight: 1 }}
              size="small"
              variant="outlined"
            />
            <Typography component="h4">:</Typography>
            <TextField
              margin="dense"
              onKeyPress={(e) => {
                e.keyCode === ENTER_KEYCODE && handleAddChild();
              }}
              onChange={(e) => {
                setNewChild(e.target.value);
              }}
              label="Child"
              sx={{ marginLeft: 1 }}
              size="small"
              fullWidth
              variant="outlined"
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={handleCloseDialog}>Cancel</Button>
          <Button disabled={!isValidLanguageCode} onClick={handleAddChild}>
            Add
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default ListEntryChildren;
