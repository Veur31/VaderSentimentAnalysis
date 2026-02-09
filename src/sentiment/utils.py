def load_data(file_path):
    import pandas as pd
    
    # Load the CSV file and return the contents as a list of texts
    data = pd.read_csv(file_path)
    return data['text'].tolist()  # Assuming the CSV has a column named 'text'