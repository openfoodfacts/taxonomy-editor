/* generated using openapi-typescript-codegen -- do no edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type EntryNode = {
  id: string;
  modified?: number | null;
  precedingLines?: Array<string>;
  mainLanguage: string;
  tags: Record<string, Array<string>>;
  tagsIds: Record<string, Array<string>>;
  properties: Record<string, string>;
  comments: Record<string, Array<string>>;
  isExternal?: boolean;
  originalTaxonomy?: string | null;
};
