# Picture Book TTS Generator - Design Decisions

This document outlines the key design and feature decisions for the Picture Book TTS Generator project.

## Confirmed Requirements

| Feature Module      | Confirmed Solution                                                                 |
| :------------------ | :--------------------------------------------------------------------------------- |
| **Image Sorting**   | Automatically sort by filename, with support for manual drag-and-drop reordering.    |
| **Roles & Voices**  | **Manual (Scheme B)**: The system identifies roles, and the user manually selects a specific voice for each role from a voice library. |
| **TTS Engine**      | Pluggable architecture, initially integrating **MiniMax TTS** with multiple voice options. |
| **LLM Correction**  | **Required**: Users must be able to freely edit LLM-generated text and re-assign the speaker for any line of dialogue. |
| **Project Management**| **Required**: Users can save (image order, text, role configurations) and load projects. |
| **Audio Output**    | **Support Both**: Export individual audio files per page and a single, fully concatenated audio file. |

## UI/UX Design

The project will adopt **Scheme A (Classic 3-Column Layout)** for the user interface.

### Rationale
1.  **Editing Efficiency**: The three-column design (Page List | Content Editor | Configuration Panel) provides the highest efficiency for complex tasks involving multiple pages and characters.
2.  **Feature Visibility**: All core functionalities, especially detailed controls for role and voice assignment, are immediately accessible on the main screen, reducing the learning curve for users who need fine-grained control.
