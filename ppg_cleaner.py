import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.widgets import SpanSelector
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter import ttk
import numpy as np

class PPGCleaner:
    def __init__(self):
        self.df = None
        self.ppg_col = None
        self.time_col = None
        self.selected_range = None
        self.clean_segment = None
        
    def select_file(self):
        """Open file dialog to select CSV file"""
        root = tk.Tk()
        root.withdraw()
        file_path = filedialog.askopenfilename(
            title="Select PPG CSV file",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        root.destroy()
        
        if file_path:
            try:
                self.df = pd.read_csv(file_path)
                print(f"\nFile loaded successfully: {file_path}")
                print(f"Columns found: {list(self.df.columns)}")
                return True
            except Exception as e:
                print(f"Error loading file: {e}")
                return False
        return False
    
    def select_columns(self):
        """GUI to select PPG and time columns"""
        root = tk.Tk()
        root.title("Select Columns")
        root.geometry("400x200")
        
        columns = list(self.df.columns)
        
        # Time column selection
        tk.Label(root, text="Select Time Column:", font=('Arial', 10)).pack(pady=5)
        time_combo = ttk.Combobox(root, values=columns, state='readonly', width=30)
        time_combo.pack(pady=5)
        time_combo.current(0)
        
        # PPG column selection
        tk.Label(root, text="Select PPG Column:", font=('Arial', 10)).pack(pady=5)
        ppg_combo = ttk.Combobox(root, values=columns, state='readonly', width=30)
        ppg_combo.pack(pady=5)
        if len(columns) > 1:
            ppg_combo.current(1)
        else:
            ppg_combo.current(0)
        
        def on_submit():
            self.time_col = time_combo.get()
            self.ppg_col = ppg_combo.get()
            root.quit()
            root.destroy()
        
        tk.Button(root, text="Submit", command=on_submit, 
                 bg='green', fg='white', font=('Arial', 10, 'bold')).pack(pady=20)
        
        root.mainloop()
        
        print(f"\nSelected columns:")
        print(f"  Time: {self.time_col}")
        print(f"  PPG: {self.ppg_col}")
    
    def select_clean_region(self):
        """Interactive plot to select clean PPG region"""
        fig, ax = plt.subplots(figsize=(12, 6))
        
        time_data = self.df[self.time_col].values
        ppg_data = self.df[self.ppg_col].values
        
        line, = ax.plot(time_data, ppg_data, 'b-', linewidth=0.8)
        ax.set_xlabel('Time', fontsize=12)
        ax.set_ylabel('PPG Signal', fontsize=12)
        ax.set_title('Select Clean Region (Click and Drag)', fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3)
        
        # Store selected region
        selected_span = {'start': None, 'end': None}
        span_rect = None
        
        def onselect(xmin, xmax):
            selected_span['start'] = xmin
            selected_span['end'] = xmax
            
            # Find indices
            idx_start = np.argmin(np.abs(time_data - xmin))
            idx_end = np.argmin(np.abs(time_data - xmax))
            
            # Highlight selected region
            nonlocal span_rect
            if span_rect:
                span_rect.remove()
            span_rect = ax.axvspan(xmin, xmax, alpha=0.3, color='green')
            
            fig.canvas.draw_idle()
            
            print(f"\nSelected region: {xmin:.2f} to {xmax:.2f}")
            print(f"Indices: {idx_start} to {idx_end}")
        
        span = SpanSelector(ax, onselect, 'horizontal', useblit=True,
                           props=dict(alpha=0.3, facecolor='green'),
                           interactive=True, drag_from_anywhere=True)
        
        plt.tight_layout()
        print("\n=== Instructions ===")
        print("1. Use mouse to pan (click and drag with middle/right button)")
        print("2. Click and drag to select clean region")
        print("3. Close the window when done")
        plt.show()
        
        # Store selected range
        if selected_span['start'] is not None and selected_span['end'] is not None:
            idx_start = np.argmin(np.abs(time_data - selected_span['start']))
            idx_end = np.argmin(np.abs(time_data - selected_span['end']))
            
            self.selected_range = (idx_start, idx_end)
            self.clean_segment = ppg_data[idx_start:idx_end+1]
            
            print(f"\nClean segment extracted: {len(self.clean_segment)} samples")
            return True
        else:
            print("\nNo region selected!")
            return False
    
    def create_clean_ppg(self):
        """Tile the clean segment across entire timeline"""
        total_length = len(self.df)
        segment_length = len(self.clean_segment)
        
        # Calculate how many times to repeat
        num_repeats = int(np.ceil(total_length / segment_length))
        
        # Tile the clean segment
        clean_ppg = np.tile(self.clean_segment, num_repeats)[:total_length]
        
        print(f"\nClean PPG created:")
        print(f"  Original length: {total_length}")
        print(f"  Segment length: {segment_length}")
        print(f"  Times repeated: {num_repeats}")
        
        return clean_ppg
    
    def save_cleaned_data(self, clean_ppg):
        """Save cleaned PPG to new CSV file"""
        root = tk.Tk()
        root.withdraw()
        
        # Ask for output filename
        output_path = filedialog.asksaveasfilename(
            title="Save cleaned PPG data",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        root.destroy()
        
        if output_path:
            # Create new dataframe with only time and cleaned PPG
            output_df = pd.DataFrame({
                self.time_col: self.df[self.time_col],
                self.ppg_col: clean_ppg
            })
            
            output_df.to_csv(output_path, index=False)
            print(f"\nCleaned data saved to: {output_path}")
            
            # Show comparison plot
            self.show_comparison(clean_ppg)
            return True
        else:
            print("\nSave cancelled")
            return False
    
    def show_comparison(self, clean_ppg):
        """Show before/after comparison"""
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8))
        
        time_data = self.df[self.time_col].values
        original_ppg = self.df[self.ppg_col].values
        
        # Original
        ax1.plot(time_data, original_ppg, 'r-', linewidth=0.8, label='Original')
        ax1.set_xlabel('Time')
        ax1.set_ylabel('PPG Signal')
        ax1.set_title('Original PPG Signal', fontweight='bold')
        ax1.grid(True, alpha=0.3)
        ax1.legend()
        
        # Cleaned
        ax2.plot(time_data, clean_ppg, 'g-', linewidth=0.8, label='Cleaned')
        ax2.set_xlabel('Time')
        ax2.set_ylabel('PPG Signal')
        ax2.set_title('Cleaned PPG Signal', fontweight='bold')
        ax2.grid(True, alpha=0.3)
        ax2.legend()
        
        plt.tight_layout()
        print("\nShowing comparison plot...")
        plt.show()
    
    def run(self):
        """Main workflow"""
        print("=" * 50)
        print("PPG Signal Cleaner")
        print("=" * 50)
        
        # Step 1: Select file
        if not self.select_file():
            print("No file selected. Exiting.")
            return
        
        # Step 2: Select columns
        self.select_columns()
        
        # Step 3: Select clean region
        if not self.select_clean_region():
            print("No clean region selected. Exiting.")
            return
        
        # Step 4: Create clean PPG
        clean_ppg = self.create_clean_ppg()
        
        # Step 5: Save cleaned data
        self.save_cleaned_data(clean_ppg)
        
        print("\n" + "=" * 50)
        print("Process completed successfully!")
        print("=" * 50)


if __name__ == "__main__":
    cleaner = PPGCleaner()
    cleaner.run()
