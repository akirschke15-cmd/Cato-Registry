interface ErrorStateProps {
  message: string;
  onRetry?: () => void;
}

function ErrorState({ message, onRetry }: ErrorStateProps) {
  return (
    <div className="flex flex-col items-center justify-center py-16 px-6 text-center">
      {/* Error icon */}
      <div className="mb-4 w-12 h-12 rounded-full bg-error/20 flex items-center justify-center">
        <svg
          className="w-6 h-6 text-error"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
          aria-hidden="true"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126zM12 15.75h.007v.008H12v-.008z"
          />
        </svg>
      </div>

      <h3 className="text-lg font-semibold text-slate-200 mb-2">
        Something went wrong
      </h3>
      <p className="text-sm text-slate-400 max-w-md mb-6">{message}</p>

      {onRetry != null && (
        <button
          type="button"
          onClick={onRetry}
          className="px-4 py-2 bg-swa-blue hover:bg-swa-blue-light text-white text-sm font-medium rounded-md transition-colors"
        >
          Try again
        </button>
      )}
    </div>
  );
}

export default ErrorState;
