type HttpError = { response?: { status?: number } };

export const isNetworkError = (error: unknown) =>
  !(error as HttpError).response;

export const describeLoadError = (error: unknown) => {
  if (isNetworkError(error)) {
    return "Cannot reach the server. Check that it is running and try again.";
  }
  const status = (error as HttpError).response?.status;
  return `The server returned an error (${status}). Please try again.`;
};
