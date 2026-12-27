import { Alert, Box, Snackbar, Typography, Button } from "@mui/material";
import SaveIcon from "@mui/icons-material/esm/Save";
import CircularProgress from "@mui/material/CircularProgress";
import { useMemo, useState } from "react";
import ListEntryParents from "./ListEntryParents";
import ListEntryChildren from "./ListEntryChildren";
import { ListTranslations } from "./ListTranslations";
import ListAllEntryProperties from "./ListAllEntryProperties";
import { EntryContext } from "./EntryContext";
import ListAllNonEntryInfo from "./ListAllNonEntryInfo";
import equal from "fast-deep-equal";
import { createURL, getNodeType, toSnakeCase } from "@/utils";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { DefaultService } from "@/client";
import { DestructuredEntryNode } from "@/backend-types/types";

interface AccumulateAllComponentsProps {
  id: string;
  taxonomyName: string;
  branchName: string;
  isReadOnly: boolean;
}

/**
 * Component used for rendering node information
 * If node is an "entry": Relations, translations, comments and properties are rendered
 * If node is an "stopword/synonym": Stopwords/synonyms, language and comments are rendered
 * If node is "header/footer": Comments are rendered
 */
const AccumulateAllComponents = ({
  id,
  taxonomyName,
  branchName,
  isReadOnly,
}: AccumulateAllComponentsProps) => {
  // Finding URL to send requests
  const url = createURL(taxonomyName, branchName, id);
  const urlPrefix = `/${taxonomyName}/${branchName}`;
  const isEntry = getNodeType(id) === "entry";

  const {
    data: rawNode,
    isPending,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: [
      "findOneEntryTaxonomyNameBranchEntryEntryGet",
      taxonomyName,
      branchName,
      id,
    ],
    queryFn: async () => {
      return await DefaultService.findOneEntryTaxonomyNameBranchEntryEntryGet(
        branchName,
        taxonomyName,
        id,
      );
    },
  });

  // Intermediate destructuring step. Migrate to @/client/models/EntryNode when possible
  const node: DestructuredEntryNode | null = useMemo(() => {
    if (!rawNode) return null;
    const {
      tags: _tags,
      properties: _properties,
      comments: _comments,
      ...destructuredNode
    } = {
      ...rawNode,
      ...rawNode.tags,
      ...rawNode.properties,
      ...rawNode.comments,
    };
    return destructuredNode;
  }, [rawNode]);

  const [nodeObject, setNodeObject] = useState<DestructuredEntryNode | null>(
    null,
  ); // Storing updates to node
  const [originalNodeObject, setOriginalNodeObject] =
    useState<DestructuredEntryNode | null>(null); // For tracking changes
  const [updateChildren, setUpdateChildren] = useState(null); // Storing updates of children in node
  const [previousUpdateChildren, setPreviousUpdateChildren] = useState(null); // Tracking changes of children
  const [open, setOpen] = useState(false); // Used for Dialog component
  const [isSaving, setIsSaving] = useState(false);
  const [isSaveError, setIsSaveError] = useState(false); // Used for displaying error message if save failed
  const [saveErrorMessage, setSaveErrorMessage] = useState(""); // Error message if save failed
  const navigate = useNavigate();

  if (previousUpdateChildren === null && updateChildren !== null) {
    setPreviousUpdateChildren(updateChildren);
  }

  const childrenChanged = !equal(updateChildren, previousUpdateChildren);
  const hasChanges = !nodeObject
    ? false
    : !equal(nodeObject, originalNodeObject) || childrenChanged;

  if (
    (!nodeObject && node) ||
    (originalNodeObject && !childrenChanged && !equal(node, originalNodeObject))
  ) {
    setNodeObject(node);
    setOriginalNodeObject(node);
  }

  // Displaying error messages if any
  if (isError) {
    return (
      <Typography sx={{ ml: 4 }} variant="h5">
        {error.message}
      </Typography>
    );
  }

  // Loading...
  if (isPending && !node) {
    return (
      <Box
        style={{
          display: "flex",
          justifyContent: "center",
          alignItems: "center",
          height: "100vh",
        }}
      >
        <CircularProgress sx={{ textAlign: "center" }} />
      </Box>
    );
  }

  // Helper functions for Dialog component
  const handleClose = () => {
    setOpen(false);
    setIsSaveError(false);
  };

  // Function handling updation of node
  const handleSubmit = () => {
    if (!nodeObject || isSaving) return;
    const { id: _, ...data } = { ...nodeObject }; // ID not allowed in POST

    const dataToBeSent: Record<string, unknown> = {};
    // Remove UUIDs from data
    Object.keys(data).forEach((key) => {
      if (!key.endsWith("uuid")) {
        dataToBeSent[key] = data[key];
      }
    });
    if (isEntry && childrenChanged) {
      dataToBeSent.childChanges = {
        original: previousUpdateChildren,
        updated: updateChildren,
      };
    }
    setIsSaving(true);
    fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(dataToBeSent),
    })
      .then(async (res) => {
        if (!res.ok) {
          const errorMessage = await res.text();
          throw Error(JSON.parse(errorMessage).detail);
        }
        const saved = isEntry ? await res.json() : null;
        const newId = isEntry ? saved.id : id;
        if (dataToBeSent.childChanges) {
          if (!Array.isArray(saved.childIds)) {
            throw Error(
              "Child edits could not be confirmed. Check the entry before retrying.",
            );
          }
          setUpdateChildren(saved.childIds);
          setPreviousUpdateChildren(saved.childIds);
        }
        setOpen(true);
        if (newId !== id) {
          navigate(
            `/${toSnakeCase(taxonomyName)}/${branchName}/entry/${newId}`,
          );
        } else {
          await refetch();
        }
      })
      .catch((error) => {
        setIsSaveError(true);
        setSaveErrorMessage(error.message);
      })
      .finally(() => setIsSaving(false));
  };
  return (
    <Box>
      {/* Based on isEntry, respective components are rendered */}
      {isEntry ? (
        <Box>
          {!!nodeObject && (
            <>
              <ListEntryParents
                fetchUrl={url + "/parents"}
                linkHrefPrefix={urlPrefix}
              />
              <ListEntryChildren
                key={nodeObject.modified}
                url={url + "/children"}
                urlPrefix={urlPrefix}
                updateChildren={updateChildren}
                setUpdateNodeChildren={setUpdateChildren}
                previousUpdateChildren={previousUpdateChildren}
                setPreviousUpdateChildren={setPreviousUpdateChildren}
                hasChanges={hasChanges}
                isSaving={isSaving}
              />
              <EntryContext node={nodeObject} isReadOnly={isReadOnly} />
              <ListTranslations
                originalNodeObject={originalNodeObject}
                nodeObject={nodeObject}
                setNodeObject={setNodeObject}
                isReadOnly={isReadOnly}
              />
              <ListAllEntryProperties
                nodeObject={nodeObject}
                setNodeObject={setNodeObject}
                isReadOnly={isReadOnly}
              />
              {/* Sticky button for submitting edits */}
              {hasChanges && (
                <div
                  style={{
                    backgroundColor: "white",
                    position: "sticky",
                    bottom: 0,
                    zIndex: 1,
                  }}
                >
                  <Button
                    onClick={handleSubmit}
                    disabled={isSaving}
                    variant="contained"
                    sx={{
                      minHeight: "3rem",
                      borderRadius: "2rem",
                      marginTop: 2,
                      marginBottom: 2,
                      marginLeft: 4,
                    }}
                  >
                    <SaveIcon sx={{ mr: 1 }} />
                    Save Changes
                  </Button>
                </div>
              )}
            </>
          )}
        </Box>
      ) : (
        <>
          <ListAllNonEntryInfo
            nodeObject={nodeObject}
            id={id}
            setNodeObject={setNodeObject}
          />
        </>
      )}
      {/* Snackbar for acknowledgment of update */}
      <Snackbar
        anchorOrigin={{ vertical: "top", horizontal: "right" }}
        open={open}
        autoHideDuration={3000}
        onClose={handleClose}
      >
        <Alert
          elevation={6}
          variant="filled"
          onClose={handleClose}
          severity="success"
        >
          The node has been successfully updated!
        </Alert>
      </Snackbar>
      <Snackbar
        anchorOrigin={{ vertical: "top", horizontal: "right" }}
        open={isSaveError}
        autoHideDuration={3000}
        onClose={handleClose}
      >
        <Alert
          elevation={6}
          variant="filled"
          onClose={handleClose}
          severity="error"
        >
          {saveErrorMessage}
        </Alert>
      </Snackbar>
    </Box>
  );
};
export default AccumulateAllComponents;
