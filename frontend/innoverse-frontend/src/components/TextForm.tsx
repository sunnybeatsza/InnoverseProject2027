import { useRef, useState } from "react";
import type { ChangeEvent, FormEvent } from "react";
import "./TextForm.css";

const MAX_BYTES = 10 * 1024 * 1024;

function TextForm() {
    const [message, setMessage] = useState("");
    const [selectedFile, setSelectedFile] = useState<File | null>(null);
    const [submittedMessage, setSubmittedMessage] = useState("");
    const [summary, setSummary] = useState("");
    const [error, setError] = useState("");
    const [isSubmitting, setIsSubmitting] = useState(false);

    const fileInputRef = useRef<HTMLInputElement>(null);

    function clearFile() {
        setSelectedFile(null);

        if (fileInputRef.current) {
            fileInputRef.current.value = "";
        }
    }

    function handleTextChange(event: ChangeEvent<HTMLTextAreaElement>) {
        setMessage(event.target.value);
        setSubmittedMessage("");
        setError("");
    }

    function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
        const file = event.target.files?.[0] ?? null;

        setSubmittedMessage("");
        setError("");

        if (!file) {
            setSelectedFile(null);
            return;
        }

        if (!file.name.toLowerCase().endsWith(".txt")) {
            event.target.value = "";
            setSelectedFile(null);
            setError("Only .txt files are supported.");
            return;
        }

        if (file.size > MAX_BYTES) {
            event.target.value = "";
            setSelectedFile(null);
            setError("File exceeds the 10 MB limit.");
            return;
        }

        setSelectedFile(file);
    }

    async function handleSubmit(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();
        setSubmittedMessage("");
        setError("");

        const formData = new FormData();

        if (selectedFile) {
            formData.append("file", selectedFile);
        } else {
            if (!message.trim()) {
                setError("Enter text or select a .txt file.");
                return;
            }

            const encodedLength = new TextEncoder().encode(message).length;
            if (encodedLength > MAX_BYTES) {
                setError("Text exceeds the 10 MB limit.");
                return;
            }

            formData.append("text", message);
        }

        setIsSubmitting(true);

        try {
            const response = await fetch("/api/text", {
                method: "POST",
                body: formData,
            });

            const result = await response
                .json()
                .catch(() => null);

            if (!response.ok) {
                const detail =
                    typeof result?.detail === "string"
                        ? result.detail
                        : "Submission failed.";

                setError(detail);
                return;
            }

            const writeStatus =
                result?.write?.status === "inserted"
                    ? "Saved"
                    : "Received";

            const summary =
                typeof result?.summary?.text === "string"
                    ? result.summary.text
                    : null;

            setSubmittedMessage(
                `${writeStatus} submission #${result.write.id}: ` +
                `${result.characters} characters from ${result.source}.`
            );

            setSummary(summary ?? "");
        } catch {
            setError("Could not contact the server.");
        } finally {
            setIsSubmitting(false);
        }
    }

    return (
        <section className="text-form" aria-labelledby="text-form-title">
            <h2 id="text-form-title" className="text-form__title">
                Message Form
            </h2>

            <p className="text-form__description">
                Paste text or select a UTF-8 text file.
            </p>

            <form className="text-form__form" onSubmit={handleSubmit}>
                <div className="text-form__field">
                    <label className="text-form__label" htmlFor="message">
                        Enter your message
                    </label>

                    <textarea
                        className="text-form__textarea"
                        id="message"
                        name="message"
                        rows={12}
                        value={message}
                        disabled={selectedFile !== null}
                        onChange={handleTextChange}
                    />

                    <div className="text-form__field-footer">
                        <span>Plain text</span>
                        <span>{new TextEncoder().encode(message).length} bytes</span>
                    </div>
                </div>

                <div className="text-form__divider" aria-hidden="true">
                    <span>or</span>
                </div>

                <div className="text-form__field">
                    <label className="text-form__label" htmlFor="text-file">
                        Upload a .txt file
                    </label>

                    <input
                        className="text-form__file"
                        ref={fileInputRef}
                        type="file"
                        id="text-file"
                        name="text-file"
                        accept=".txt,text/plain"
                        disabled={isSubmitting}
                        onChange={handleFileChange}
                    />
                </div>

                {selectedFile && (
                    <div className="text-form__selected-file">
                        <span className="text-form__filename">
                            {selectedFile.name}
                        </span>
                        <button
                            className="text-form__remove-button"
                            type="button"
                            onClick={clearFile}
                            disabled={isSubmitting}
                        >
                            Remove
                        </button>
                    </div>
                )}

                <div className="text-form__actions">
                    <button
                        className="text-form__submit"
                        type="submit"
                        disabled={isSubmitting}
                    >
                        {isSubmitting ? "Submitting…" : "Submit"}
                    </button>
                </div>
            </form>

            {error && (
                <div className="text-form__notice text-form__notice--error" role="alert">
                    {error}
                </div>
            )}

            {submittedMessage && (
                <div className="text-form__notice text-form__notice--success" role="status">
                    {submittedMessage}
                </div>
            )}
        </section>
    );
}

export default TextForm;