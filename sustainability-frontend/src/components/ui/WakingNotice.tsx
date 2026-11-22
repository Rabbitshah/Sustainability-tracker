// Free hosting puts the API to sleep when idle; the first call after that is slow.
export default function WakingNotice() {
  return (
    <p role="status" className="mt-4 text-center text-sm text-zinc-500">
      Server is waking up, this can take up to a minute.
    </p>
  );
}
