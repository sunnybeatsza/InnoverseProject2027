
import { useState } from "react";
import type { FormEvent } from "react";

function TextForm() {
    // State declarations
    const [message, setMessage] = useState("");
    const [submittedMessage, setSubmittedMessage] = useState("");

    // Form submission handler
    function handleSubmit(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();

        if (!message.trim()) {
            return;
        }

        setSubmittedMessage(message);
        setMessage("");
    }

    // Component UI
    return (
        <div>
            <h2>Message Form</h2>

            <form onSubmit={handleSubmit}>
                <label htmlFor="message">
                    Enter your message:
                </label>

                <input
                    type="text"
                    id="message"
                    name="message"
                    value={message}
                    onChange={(event) =>
                        setMessage(event.target.value)
                    }
                />

                <button type="submit">
                    Submit
                </button>
            </form>

            {submittedMessage && (
                <div>
                    <h4>Submitted message:</h4>
                    <p>{submittedMessage}</p>
                </div>
            )}
        </div>
    );
}

export default TextForm;
