import { render, screen } from "@testing-library/react";
import Identity from "./Identity";

test("is the page heading on home", () => {
  render(<Identity compact={false} heading />);
  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("rachzy");
  expect(screen.getByText("Henrique Ferreira")).toBeInTheDocument();
  expect(screen.getByRole("img")).toHaveAttribute(
    "src",
    expect.stringMatching(/\/images\/pfp\.jpg$/)
  );
});

test("is plain text elsewhere", () => {
  render(<Identity compact heading={false} />);
  expect(screen.queryByRole("heading")).toBeNull();
  expect(screen.getByText("rachzy")).toBeInTheDocument();
});
